"""Write-off requests, notifications and CSV reports."""
import csv
import io
from datetime import datetime

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased

from ..core.database import get_db
from ..core.security import require
from ..models import (Location, Product, PurchaseOrder, SalesOrder, StockCount, Transfer, Unit, User, Warehouse,
                      WriteOffRequest)
from ..core.query import Page, Size, count, paged
from ..schemas import WriteOffIn
from ..services.alerts import watch_stock
from ..services import writeoffs
from ..services.reports import low_stock_query, over_capacity, report_query
from .stock import Key

router = APIRouter(prefix="/api", tags=["extras"], dependencies=[Depends(watch_stock)])
view, move, adjust = require("stock.view"), require("stock.move"), require("stock.adjust")
ROW_LIMIT = 20000
PREVIEW = 100


@router.get("/writeoffs")
def list_requests(status: str = Query("", max_length=20), page: int = Page,
                  size: int = Size, user=Depends(move), db: Session = Depends(get_db)):
    asker, decider = aliased(User), aliased(User)
    q = (select(WriteOffRequest.id, WriteOffRequest.kind, WriteOffRequest.quantity, WriteOffRequest.reason,
                WriteOffRequest.status, WriteOffRequest.created_at, WriteOffRequest.requested_by,
                Product.name.label("product"), Unit.code.label("unit"), Location.name.label("location"),
                Warehouse.name.label("warehouse"), asker.full_name.label("asked_by"),
                decider.full_name.label("decided_by"))
         .join(Product, Product.id == WriteOffRequest.product_id).join(Unit, Unit.id == Product.unit_id)
         .join(Location, Location.id == WriteOffRequest.location_id)
         .join(Warehouse, Warehouse.id == Location.warehouse_id)
         .join(asker, asker.id == WriteOffRequest.requested_by)
         .outerjoin(decider, decider.id == WriteOffRequest.decided_by)
         .where(WriteOffRequest.organization_id == user.org_id))
    if status:
        q = q.where(WriteOffRequest.status == status)
    return paged(db, q, (WriteOffRequest.id.desc(),), page, size)


@router.post("/writeoffs", status_code=201)
def create_request(body: WriteOffIn, key: str = Key, user=Depends(move), db: Session = Depends(get_db)):
    return writeoffs.request(db, user, body, key)


@router.post("/writeoffs/{request_id}/approve")
def approve(request_id: int, key: str = Key, user=Depends(adjust), db: Session = Depends(get_db)):
    writeoffs.approve(db, user, request_id, key)
    return {"id": request_id}


@router.post("/writeoffs/{request_id}/reject")
def reject(request_id: int, user=Depends(adjust), db: Session = Depends(get_db)):
    return writeoffs.reject(db, user, request_id)


@router.get("/notifications")
def notifications(user=Depends(view), db: Session = Depends(get_db)):
    """Worked out from the current state, so there is nothing to mark as read or to go stale."""
    org, allowed = user.org_id, user.permissions

    found = []

    def add(needs, value, label, to):
        if needs in allowed and value:
            found.append({"count": value, "label": label, "to": to})

    add("stock.adjust", count(db, WriteOffRequest, org, WriteOffRequest.status == "pending"),
        "Write-offs waiting for approval", "/approvals")
    add("count.approve", count(db, StockCount, org, StockCount.status == "submitted"), "Stock counts to approve", "/counts")
    add("stock.move", count(db, Transfer, org, Transfer.status == "in_transit"), "Transfers on the way", "/transfers")
    add("stock.move", count(db, PurchaseOrder, org, PurchaseOrder.status.in_(("approved", "partially_received"))),
        "Purchase orders waiting for goods", "/purchases")
    add("stock.move", count(db, SalesOrder, org, SalesOrder.status.in_(("confirmed", "partially_dispatched"))),
        "Sales orders still to send", "/sales")
    add("stock.view", db.scalar(select(func.count()).select_from(low_stock_query(org).subquery())),
        "Products low on stock", "/")
    add("stock.move", len(over_capacity(db, org)), "Locations over capacity", "/warehouses")
    add("users.manage", 0 if user.has_recovery_code else 1, "Recovery code not set up yet", "/account")
    return found


def safe(value):
    """Stop spreadsheet programs from running text that looks like a formula."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return "" if value is None else value


def _preview(db: Session, q):
    """The first rows of a report, to read on screen. The CSV has all of them."""
    result = db.execute(q.limit(PREVIEW + 1))
    columns, rows = list(result.keys()), [dict(r) for r in result.mappings()]
    return {"columns": columns, "rows": rows[:PREVIEW], "more": len(rows) > PREVIEW}


@router.get("/reports/{name}")
def report(name: str, warehouse_id: int | None = None, location_id: int | None = None, start: datetime | None = None, end: datetime | None = None,
           preview: bool = False, user=Depends(view), db: Session = Depends(get_db)):
    q, dated = report_query(name, user.org_id, warehouse_id, location_id)
    if dated is not None and start:
        q = q.where(dated >= start)
    if dated is not None and end:
        q = q.where(dated < end)
    if preview:
        return _preview(db, q)
    result = db.execute(q.limit(ROW_LIMIT))
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(result.keys())
    writer.writerows([safe(v) for v in row] for row in result)
    # The BOM makes Excel read non-English names correctly.
    return Response("\ufeff" + out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{name}.csv"'})
