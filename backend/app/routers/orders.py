from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.errors import not_found
from ..core.query import Page, Search, Size, matches, paged
from ..core.security import require
from ..models import (AuditLog, GoodsReceiptItem, Location, Reservation, Product, PurchaseOrder, PurchaseOrderItem, SalesOrder, SalesOrderItem,
                      StockCount, StockCountItem, Supplier, User, Warehouse)
from ..schemas import CountIn, CountSubmit, DispatchIn, PurchaseIn, ReceiveIn, SalesIn, SupplierEdit, SupplierIn, TransactionOut
from ..services.alerts import watch_stock
from ..services import catalog as catalog_rules
from ..services import orders
from .catalog import save
from .stock import Key

router = APIRouter(prefix="/api", tags=["orders and counts"], dependencies=[Depends(watch_stock)])
view, move, manage = require("stock.view"), require("stock.move"), require("orders.manage")
approve = require("count.approve")


def with_lines(db: Session, result: dict, item_model, parent, *columns):
    """Attach lines to a page of documents with ONE extra query."""
    ids = [r["id"] for r in result["items"]]
    rows = db.execute(select(parent.label("parent"), Product.id.label("product_id"), Product.name.label("product"), *columns)
                      .select_from(item_model).join(Product, Product.id == item_model.product_id)
                      .where(parent.in_(ids)).order_by(Product.name)).mappings().all()
    for r in result["items"]:
        r["lines"] = [{k: v for k, v in line.items() if k != "parent"} for line in rows if line["parent"] == r["id"]]
    return result


@router.get("/suppliers")
def suppliers(user=Depends(view), db: Session = Depends(get_db)):
    q = select(Supplier.id, Supplier.name, Supplier.email, Supplier.phone, Supplier.is_active).where(
        Supplier.organization_id == user.org_id).order_by(Supplier.name)
    return [dict(r) for r in db.execute(q).mappings()]


@router.post("/suppliers", status_code=201)
def create_supplier(body: SupplierIn, user=Depends(manage), db: Session = Depends(get_db)):
    return save(db, Supplier(organization_id=user.org_id, **body.model_dump()), "This supplier already exists", user.id)


@router.patch("/suppliers/{item_id}")
def edit_supplier(item_id: int, body: SupplierEdit, user=Depends(manage), db: Session = Depends(get_db)):
    return catalog_rules.edit_supplier(db, user, item_id, body.model_dump(exclude_unset=True))


@router.delete("/suppliers/{item_id}")
def delete_supplier(item_id: int, user=Depends(manage), db: Session = Depends(get_db)):
    return catalog_rules.delete(db, user, Supplier, item_id, "supplier")


@router.get("/purchases")
def purchases(status: str = Query("", max_length=30), search: str = Search, page: int = Page, size: int = Size, user=Depends(view), db: Session = Depends(get_db)):
    q = (select(PurchaseOrder.id, PurchaseOrder.po_number, PurchaseOrder.status, PurchaseOrder.expected_date,
                PurchaseOrder.warehouse_id, PurchaseOrder.supplier_id, Supplier.name.label("supplier"), Warehouse.name.label("warehouse"))
         .join(Supplier, Supplier.id == PurchaseOrder.supplier_id)
         .join(Warehouse, Warehouse.id == PurchaseOrder.warehouse_id)
         .where(PurchaseOrder.organization_id == user.org_id))
    if status:
        q = q.where(PurchaseOrder.status == status)
    if search:
        q = q.where(matches(search, PurchaseOrder.po_number, Supplier.name))
    result = paged(db, q, (PurchaseOrder.id.desc(),), page, size)
    return with_lines(db, result, PurchaseOrderItem, PurchaseOrderItem.purchase_order_id,
                      PurchaseOrderItem.qty_ordered.label("ordered"), PurchaseOrderItem.qty_received.label("done"),
                      PurchaseOrderItem.unit_price,
                      select(func.coalesce(func.sum(GoodsReceiptItem.qty_rejected), 0))
                      .where(GoodsReceiptItem.purchase_order_item_id == PurchaseOrderItem.id)
                      .scalar_subquery().label("rejected"))


@router.post("/purchases", status_code=201)
def create_purchase(body: PurchaseIn, user=Depends(manage), db: Session = Depends(get_db)):
    return orders.create_purchase(db, user, body)


@router.put("/purchases/{order_id}")
def edit_purchase(order_id: int, body: PurchaseIn, user=Depends(manage), db: Session = Depends(get_db)):
    return orders.edit_purchase(db, user, order_id, body)


@router.post("/purchases/{order_id}/receive", response_model=TransactionOut, status_code=201)
def receive_purchase(order_id: int, body: ReceiveIn, key: str = Key, user=Depends(move), db: Session = Depends(get_db)):
    return orders.receive_purchase(db, user, order_id, body, key)


@router.post("/purchases/{order_id}/{action}")
def purchase_action(order_id: int, action: Literal["approve", "cancel"], user=Depends(manage), db: Session = Depends(get_db)):
    return orders.set_purchase_status(db, user, order_id, action)


@router.get("/sales")
def sales(status: str = Query("", max_length=30), search: str = Search, page: int = Page, size: int = Size, user=Depends(view), db: Session = Depends(get_db)):
    q = select(SalesOrder.id, SalesOrder.order_number, SalesOrder.customer_name, SalesOrder.status,
               SalesOrder.created_at).where(SalesOrder.organization_id == user.org_id)
    if status:
        q = q.where(SalesOrder.status == status)
    if search:
        q = q.where(matches(search, SalesOrder.order_number, SalesOrder.customer_name))
    result = paged(db, q, (SalesOrder.id.desc(),), page, size)
    return with_lines(db, result, SalesOrderItem, SalesOrderItem.sales_order_id,
                      SalesOrderItem.qty_ordered.label("ordered"), SalesOrderItem.qty_dispatched.label("done"),
                      SalesOrderItem.unit_price,
                      select(func.coalesce(func.sum(Reservation.quantity), 0))
                      .where(Reservation.sales_order_item_id == SalesOrderItem.id, Reservation.status == "active")
                      .scalar_subquery().label("reserved"))


@router.post("/sales", status_code=201)
def create_sale(body: SalesIn, user=Depends(manage), db: Session = Depends(get_db)):
    return orders.create_sale(db, user, body)


@router.put("/sales/{order_id}")
def edit_sale(order_id: int, body: SalesIn, user=Depends(manage), db: Session = Depends(get_db)):
    return orders.edit_sale(db, user, order_id, body)


@router.post("/sales/{order_id}/dispatch", response_model=TransactionOut, status_code=201)
def dispatch_sale(order_id: int, body: DispatchIn | None = None, key: str = Key, user=Depends(move),
                  db: Session = Depends(get_db)):
    return orders.dispatch_sale(db, user, order_id, key, body.items if body else None)


@router.post("/sales/{order_id}/reserve")
def reserve_sale(order_id: int, user=Depends(manage), db: Session = Depends(get_db)):
    return orders.reserve_sale(db, user, order_id)


@router.post("/sales/{order_id}/cancel")
def cancel_sale(order_id: int, user=Depends(manage), db: Session = Depends(get_db)):
    return orders.cancel_sale(db, user, order_id)


@router.get("/counts")
def counts(page: int = Page, size: int = Size, user=Depends(view), db: Session = Depends(get_db)):
    q = (select(StockCount.id, StockCount.count_number, StockCount.status, StockCount.created_at,
                StockCount.created_by, Location.name.label("location"),
                Warehouse.name.label("warehouse"), User.full_name.label("counter"))
         .join(Location, Location.id == StockCount.location_id).join(User, User.id == StockCount.created_by)
         .join(Warehouse, Warehouse.id == Location.warehouse_id)
         .where(StockCount.organization_id == user.org_id))
    return paged(db, q, (StockCount.id.desc(),), page, size)


@router.get("/counts/{count_id}")
def count_detail(count_id: int, user=Depends(view), db: Session = Depends(get_db)):
    count = db.scalar(select(StockCount).where(StockCount.organization_id == user.org_id, StockCount.id == count_id))
    if not count:
        raise not_found("Count")
    columns = [Product.id.label("product_id"), Product.sku, Product.name.label("product"), StockCountItem.counted_qty]
    # Blind count: the system quantity is hidden while counting, so it cannot be copied.
    if count.status != "counting":
        columns += [StockCountItem.system_qty, StockCountItem.variance]
    rows = db.execute(select(*columns).join(Product, Product.id == StockCountItem.product_id)
                      .where(StockCountItem.stock_count_id == count.id).order_by(Product.name)).mappings()
    return {"id": count.id, "status": count.status, "items": [dict(r) for r in rows]}


@router.post("/counts", status_code=201)
def start_count(body: CountIn, user=Depends(move), db: Session = Depends(get_db)):
    return orders.start_count(db, user, body.location_id)


@router.post("/counts/{count_id}/submit")
def submit_count(count_id: int, body: CountSubmit, user=Depends(move), db: Session = Depends(get_db)):
    return orders.submit_count(db, user, count_id, body.items)


@router.post("/counts/{count_id}/approve")
def approve_count(count_id: int, key: str = Key, user=Depends(approve), db: Session = Depends(get_db)):
    return orders.approve_count(db, user, count_id, key)


@router.post("/counts/{count_id}/cancel")
def cancel_count(count_id: int, user=Depends(move), db: Session = Depends(get_db)):
    return orders.cancel_count(db, user, count_id)


@router.get("/activity")
def activity(page: int = Page, size: int = Size, user=Depends(require("count.approve")), db: Session = Depends(get_db)):
    q = (select(AuditLog.id, AuditLog.created_at, AuditLog.action, AuditLog.entity_type, AuditLog.old_values,
                AuditLog.new_values, func.coalesce(User.full_name, "System").label("user"))
         .outerjoin(User, User.id == AuditLog.user_id).where(AuditLog.organization_id == user.org_id))
    return paged(db, q, (AuditLog.id.desc(),), page, size)
