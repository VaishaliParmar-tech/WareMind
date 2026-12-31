"""Read-only queries shared by screens, notifications and CSV downloads."""
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from ..core.errors import not_found
from ..models import (Category, Location, Product, PurchaseOrder, PurchaseOrderItem, SalesOrder, SalesOrderItem, StockBalance,
                      StockMovement, StockTransaction, Supplier, Unit, User, Warehouse)


def movement_query(org_id: int):
    return (select(StockMovement.id, StockMovement.transaction_id, StockMovement.created_at, StockMovement.movement_type,
                   StockMovement.quantity, StockMovement.balance_after, Product.name.label("product"),
                   Warehouse.name.label("warehouse"), Location.name.label("location"), User.full_name.label("user"), StockTransaction.reason,
                   StockTransaction.transaction_type)
            .join(StockTransaction, StockTransaction.id == StockMovement.transaction_id)
            .join(Product, Product.id == StockMovement.product_id)
            .join(Location, Location.id == StockMovement.location_id)
            .join(Warehouse, Warehouse.id == Location.warehouse_id)
            .join(User, User.id == StockTransaction.created_by)
            .where(StockMovement.organization_id == org_id))


def low_stock_query(org_id: int, warehouse_id: int | None = None):
    """Active products whose free stock is at or below their reorder point."""
    totals = select(StockBalance.product_id, func.sum(StockBalance.available).label("available")).where(
        StockBalance.organization_id == org_id)
    if warehouse_id:
        totals = totals.join(Location, Location.id == StockBalance.location_id).where(
            Location.warehouse_id == warehouse_id)
    totals = totals.group_by(StockBalance.product_id).subquery()
    available = func.coalesce(totals.c.available, 0)
    return (select(Product.sku, Product.name, available.label("available"), Product.reorder_point)
            .outerjoin(totals, totals.c.product_id == Product.id)
            .where(Product.organization_id == org_id, Product.is_active, Product.reorder_point > 0,
                   available <= Product.reorder_point))


def live_locations(org_id: int):
    """Condition for locations that can be used: switched on, inside a warehouse that is switched on."""
    on = select(Warehouse.id).where(Warehouse.organization_id == org_id, Warehouse.is_active)
    return Location.is_active & Location.warehouse_id.in_(on)


def places(org_id: int, warehouse_id: int | None = None, location_id: int | None = None):
    """Ids of the locations a warehouse and/or location filter points at."""
    q = select(Location.id).where(Location.organization_id == org_id)
    if warehouse_id:
        q = q.where(Location.warehouse_id == warehouse_id)
    return q.where(Location.id == location_id) if location_id else q


def over_capacity(db: Session, org_id: int) -> list[int]:
    """Counts and reversals record what is really there, so a location can end up too full."""
    return db.scalars(
        select(Location.id).join(StockBalance, StockBalance.location_id == Location.id)
        .join(Product, Product.id == StockBalance.product_id)
        .where(Location.organization_id == org_id, Location.capacity.is_not(None))
        .group_by(Location.id)
        .having(func.sum(StockBalance.on_hand * Product.space_per_unit) > Location.capacity)).all()


def _totals(org_id: int, warehouse_id: int | None, location_id: int | None):
    """On hand and free stock per product, in one warehouse or location if asked."""
    q = (select(StockBalance.product_id, func.sum(StockBalance.on_hand).label("on_hand"),
                func.sum(StockBalance.available).label("available"))
         .join(Location, Location.id == StockBalance.location_id).where(StockBalance.organization_id == org_id))
    if warehouse_id:
        q = q.where(Location.warehouse_id == warehouse_id)
    if location_id:
        q = q.where(Location.id == location_id)
    return q.group_by(StockBalance.product_id).subquery()


def stock_summary_query(org_id: int, warehouse_id: int | None = None, location_id: int | None = None):
    """The stock report: one row for every active product, including those with nothing left."""
    totals = _totals(org_id, warehouse_id, location_id)
    on_hand, free = func.coalesce(totals.c.on_hand, 0), func.coalesce(totals.c.available, 0)
    state = case((on_hand == 0, "out_of_stock"),
                 ((Product.reorder_point > 0) & (free <= Product.reorder_point), "low_stock"), else_="in_stock")
    return (select(Product.id, Product.sku, Product.name.label("product"), Category.name.label("category"),
                   Unit.code.label("unit"), Product.unit_cost, on_hand.label("on_hand"), free.label("available"),
                   func.round(on_hand * Product.unit_cost, 2).label("value"), state.label("status"),
                   # Same rule as low_stock_query. An empty product can be both "out of stock" and due for reorder.
                   ((Product.reorder_point > 0) & (free <= Product.reorder_point)).label("needs_reorder"))
            .join(Unit, Unit.id == Product.unit_id).outerjoin(Category, Category.id == Product.category_id)
            .outerjoin(totals, totals.c.product_id == Product.id)
            .where(Product.organization_id == org_id, Product.is_active))


# ---------- CSV reports. Each returns (query, column the date filter applies to).

def _stock(org_id, warehouse_id, location_id):
    q = (select(Product.sku, Product.name.label("product"), Unit.code.label("unit"),
                Warehouse.name.label("warehouse"), Location.name.label("location"), StockBalance.on_hand,
                StockBalance.reserved, StockBalance.available, Product.unit_cost,
                func.round(StockBalance.on_hand * Product.unit_cost, 2).label("value"))
         .select_from(StockBalance).join(Product, Product.id == StockBalance.product_id)
         .join(Unit, Unit.id == Product.unit_id).join(Location, Location.id == StockBalance.location_id)
         .join(Warehouse, Warehouse.id == Location.warehouse_id)
         .where(StockBalance.organization_id == org_id, StockBalance.on_hand > 0,
                Location.id.in_(places(org_id, warehouse_id, location_id))))
    return q.order_by(Product.name, Location.name), None


def _stock_summary(org_id, warehouse_id, location_id):
    return stock_summary_query(org_id, warehouse_id, location_id).order_by(Product.name), None


def _low_stock(org_id, warehouse_id, _location_id):  # reorder points are not set per location
    return low_stock_query(org_id, warehouse_id).order_by(Product.name), None


def _movements(org_id, warehouse_id, location_id):
    q = movement_query(org_id).where(StockMovement.location_id.in_(places(org_id, warehouse_id, location_id)))
    return q.order_by(StockMovement.id.desc()), StockMovement.created_at


def _line_total(item):
    return func.round(item.qty_ordered * item.unit_price, 2).label("line_total")


def _purchases(org_id, warehouse_id, _location_id):  # an order belongs to a warehouse
    item = PurchaseOrderItem
    q = (select(PurchaseOrder.po_number, PurchaseOrder.created_at, PurchaseOrder.status,
                Supplier.name.label("supplier"), Warehouse.name.label("warehouse"), Product.sku,
                Product.name.label("product"), item.qty_ordered, item.qty_received, item.unit_price, _line_total(item))
         .select_from(item).join(PurchaseOrder, PurchaseOrder.id == item.purchase_order_id)
         .join(Supplier, Supplier.id == PurchaseOrder.supplier_id)
         .join(Warehouse, Warehouse.id == PurchaseOrder.warehouse_id)
         .join(Product, Product.id == item.product_id)
         .where(PurchaseOrder.organization_id == org_id))
    if warehouse_id:
        q = q.where(PurchaseOrder.warehouse_id == warehouse_id)
    return q.order_by(PurchaseOrder.id.desc(), Product.name), PurchaseOrder.created_at


def _sales(org_id, _warehouse_id, _location_id):
    item = SalesOrderItem  # a sales order is not tied to one warehouse
    q = (select(SalesOrder.order_number, SalesOrder.created_at, SalesOrder.status, SalesOrder.customer_name,
                Product.sku, Product.name.label("product"), item.qty_ordered, item.qty_dispatched, item.unit_price,
                _line_total(item))
         .select_from(item).join(SalesOrder, SalesOrder.id == item.sales_order_id)
         .join(Product, Product.id == item.product_id).where(SalesOrder.organization_id == org_id))
    return q.order_by(SalesOrder.id.desc(), Product.name), SalesOrder.created_at


REPORTS = {"stock": _stock, "stock-summary": _stock_summary, "low-stock": _low_stock, "movements": _movements, "purchases": _purchases,
           "sales": _sales}


def report_query(name: str, org_id: int, warehouse_id: int | None, location_id: int | None = None):
    if name not in REPORTS:
        raise not_found("Report")
    return REPORTS[name](org_id, warehouse_id, location_id)
