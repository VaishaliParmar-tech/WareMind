from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased

from ..core.database import get_db
from ..core.query import Page, Search, Size, matches, paged
from ..core.security import require
from ..models import (Location, Product, StockBalance, StockMovement, Transfer, TransferItem, Unit,
                      Warehouse)
from ..schemas import ReverseIn, StockRequest, TransactionOut, TransferCreate, TransferReceiveIn
from ..services.alerts import watch_stock
from ..services import operations
from ..services.dashboard import overview
from ..services.reports import movement_query, stock_summary_query

router = APIRouter(prefix="/api", tags=["stock"], dependencies=[Depends(watch_stock)])
view, move, adjust = require("stock.view"), require("stock.move"), require("stock.adjust")
Key = Header(..., alias="Idempotency-Key", min_length=8, max_length=80)


@router.get("/stock")
def balances(search: str = Search, location_id: int | None = None, warehouse_id: int | None = None,
             category_id: int | None = None, page: int = Page,
             size: int = Size, user=Depends(view), db: Session = Depends(get_db)):
    q = (select(Product.id.label("product_id"), Location.id.label("location_id"), Product.sku,
                Product.name.label("product"), Unit.code.label("unit"), Warehouse.name.label("warehouse"),
                Location.name.label("location"), StockBalance.on_hand, StockBalance.reserved, StockBalance.available)
         .select_from(StockBalance).join(Product, Product.id == StockBalance.product_id)
         .join(Unit, Unit.id == Product.unit_id).join(Location, Location.id == StockBalance.location_id)
         .join(Warehouse, Warehouse.id == Location.warehouse_id)
         .where(StockBalance.organization_id == user.org_id,
                StockBalance.on_hand > 0))
    if search:
        q = q.where(matches(search, Product.name, Product.sku, Product.barcode))
    if location_id:
        q = q.where(StockBalance.location_id == location_id)
    if warehouse_id:
        q = q.where(Location.warehouse_id == warehouse_id)
    if category_id:
        q = q.where(Product.category_id == category_id)
    return paged(db, q, (Product.name, Location.name, Product.id, Location.id), page, size)


@router.get("/stock/summary")
def summary(search: str = Search, warehouse_id: int | None = None, location_id: int | None = None,
            category_id: int | None = None, status: str = Query("", max_length=20), page: int = Page,
            size: int = Size, user=Depends(view), db: Session = Depends(get_db)):
    q = stock_summary_query(user.org_id, warehouse_id, location_id)
    if search:
        q = q.where(matches(search, Product.name, Product.sku, Product.barcode))
    if category_id:
        q = q.where(Product.category_id == category_id)
    if status:
        rows = q.subquery()
        wanted = rows.c.needs_reorder if status == "low_stock" else rows.c.status == status
        q = select(rows).where(wanted)
        return paged(db, q, (rows.c.product, rows.c.id), page, size)
    return paged(db, q, (Product.name, Product.id), page, size)


@router.get("/movements")
def movements(product_id: int | None = None, search: str = Search,
              movement_type: str = Query("", max_length=120), warehouse_id: int | None = None, location_id: int | None = None,
              start: datetime | None = None, end: datetime | None = None,
              page: int = Page, size: int = Size,
              user=Depends(view), db: Session = Depends(get_db)):
    q = movement_query(user.org_id)
    if product_id:
        q = q.where(StockMovement.product_id == product_id)
    if search:
        q = q.where(matches(search, Product.name, Product.sku, Product.barcode))
    if movement_type:
        q = q.where(StockMovement.movement_type.in_(movement_type.split(",")))  # one type or several
    if warehouse_id:
        q = q.where(Location.warehouse_id == warehouse_id)
    if location_id:
        q = q.where(StockMovement.location_id == location_id)
    if start:
        q = q.where(StockMovement.created_at >= start)
    if end:
        q = q.where(StockMovement.created_at <= end)
    return paged(db, q, (StockMovement.id.desc(),), page, size)


@router.post("/stock/actions/{action}", response_model=TransactionOut, status_code=201)
def stock_action(action: Literal["opening", "receive", "dispatch", "damage", "expiry", "loss", "customer_return",
                                 "supplier_return"],
                 body: StockRequest, key: str = Key, user=Depends(move), db: Session = Depends(get_db)):
    return operations.apply_action(db, user, action, body, key)


@router.post("/transactions/{transaction_id}/reverse", response_model=TransactionOut, status_code=201)
def reverse(transaction_id: int, body: ReverseIn, key: str = Key, user=Depends(adjust), db: Session = Depends(get_db)):
    return operations.reverse(db, user, transaction_id, body.reason, key)


@router.get("/transfers")
def transfers(status: str = Query("", max_length=30), page: int = Page,
              size: int = Size, user=Depends(view),
              db: Session = Depends(get_db)):
    src, dst = aliased(Location), aliased(Location)
    src_wh, dst_wh = aliased(Warehouse), aliased(Warehouse)
    q = (select(Transfer.id, Transfer.transfer_number, Transfer.status, Transfer.shipped_at, Transfer.received_at,
                src.name.label("source"), dst.name.label("destination"),
                src_wh.name.label("source_warehouse"), dst_wh.name.label("destination_warehouse"))
         .join(src, src.id == Transfer.from_location_id).join(dst, dst.id == Transfer.to_location_id)
         .join(src_wh, src_wh.id == src.warehouse_id).join(dst_wh, dst_wh.id == dst.warehouse_id)
         .where(Transfer.organization_id == user.org_id))
    if status:
        q = q.where(Transfer.status == status)
    result = paged(db, q, (Transfer.id.desc(),), page, size)
    # One extra query for all rows on the page (not one per transfer).
    lines = db.execute(
        select(TransferItem.stock_transfer_id, Product.id, Product.name, TransferItem.qty_shipped,
               TransferItem.qty_received, TransferItem.qty_lost)
        .join(Product, Product.id == TransferItem.product_id)
        .where(TransferItem.organization_id == user.org_id,
               TransferItem.stock_transfer_id.in_([t["id"] for t in result["items"]]))).all()
    for t in result["items"]:
        t["lines"] = [{"product_id": p, "product": n, "quantity": sent, "received": got, "lost": lost}
                      for tid, p, n, sent, got, lost in lines if tid == t["id"]]
    return result


@router.post("/transfers", response_model=TransactionOut, status_code=201)
def create_transfer(body: TransferCreate, key: str = Key, user=Depends(move), db: Session = Depends(get_db)):
    return operations.create_transfer(db, user, body, key)


@router.post("/transfers/{transfer_id}/receive", response_model=TransactionOut)
def receive_transfer(transfer_id: int, body: TransferReceiveIn | None = None, key: str = Key, user=Depends(move),
                     db: Session = Depends(get_db)):
    return operations.receive_transfer(db, user, transfer_id, key, body.items if body else None)


@router.post("/transfers/{transfer_id}/cancel", response_model=TransactionOut)
def cancel_transfer(transfer_id: int, key: str = Key, user=Depends(move), db: Session = Depends(get_db)):
    return operations.cancel_transfer(db, user, transfer_id, key)


@router.get("/locations/summary")
def location_summary(user=Depends(view), db: Session = Depends(get_db)):
    """What each location holds (products and capacity used), for the warehouse screen. One query."""
    rows = db.execute(
        select(StockBalance.location_id, func.count().label("products"),
               func.sum(StockBalance.on_hand * Product.space_per_unit).label("used"))
        .join(Product, Product.id == StockBalance.product_id)
        .where(StockBalance.organization_id == user.org_id, StockBalance.on_hand > 0)
        .group_by(StockBalance.location_id)).mappings()
    return [dict(r) for r in rows]


@router.get("/warehouses/summary")
def warehouse_summary(user=Depends(view), db: Session = Depends(get_db)):
    """Different products and their value (at unit cost) in each warehouse. One query for all of them."""
    rows = db.execute(
        select(Location.warehouse_id, func.count(func.distinct(StockBalance.product_id)).label("products"),
               func.round(func.sum(StockBalance.on_hand * func.coalesce(Product.unit_cost, 0)), 2).label("value"))
        .select_from(StockBalance).join(Location, Location.id == StockBalance.location_id)
        .join(Product, Product.id == StockBalance.product_id)
        .where(StockBalance.organization_id == user.org_id, StockBalance.on_hand > 0)
        .group_by(Location.warehouse_id)).mappings()
    return [dict(r) for r in rows]


@router.get("/dashboard")
def dashboard(tz_offset: int = Query(0, ge=-840, le=840), warehouse_id: int | None = None,
              location_id: int | None = None, user=Depends(view), db: Session = Depends(get_db)):
    """One request for the whole dashboard."""
    return overview(db, user.org_id, tz_offset, warehouse_id, location_id)
