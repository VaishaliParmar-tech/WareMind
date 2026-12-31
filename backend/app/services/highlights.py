"""The few numbers at the top of each screen. One small function per screen."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..core.errors import not_found
from ..core.query import count
from .reports import live_locations, low_stock_query, stock_summary_query
from ..models import (AuditLog, Location, Product, PurchaseOrder, PurchaseOrderItem, Role, SalesOrder, SalesOrderItem,
                      StockBalance, StockCount, StockMovement, Transfer, User, Warehouse, WriteOffRequest, user_roles)


def _card(label: str, value, **extra) -> dict:
    return {"label": label, "value": value, **extra}


def _money(label: str, total) -> dict:
    return _card(label, round(float(total or 0)), money=True)


def _since(days: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days)


def _stock_value(db: Session, org: int) -> dict:
    return _money("Stock value", db.scalar(
        select(func.sum(StockBalance.on_hand * Product.unit_cost)).join(Product, Product.id == StockBalance.product_id)
        .where(StockBalance.organization_id == org)))


def _holding(db: Session, org: int, column) -> int:
    """How many different products or locations currently hold stock."""
    return db.scalar(select(func.count(column.distinct())).where(
        StockBalance.organization_id == org, StockBalance.on_hand > 0))


def _by_status(db: Session, org: int, model, names: list[tuple[str, str]]) -> list[dict]:
    found = dict(db.execute(select(model.status, func.count()).where(model.organization_id == org)
                            .group_by(model.status)).all())
    return [_card(label, found.get(key, 0), status=key) for key, label in names]


def _transfers(db, org):
    return _by_status(db, org, Transfer, [("in_transit", "On the way"), ("received", "Received"),
                                          ("cancelled", "Cancelled")])


def _purchases(db, org):
    cards = _by_status(db, org, PurchaseOrder, [("draft", "Draft"), ("approved", "Waiting for goods"),
                                                ("partially_received", "Part received"), ("received", "Received")])
    item = PurchaseOrderItem
    to_arrive = db.scalar(
        select(func.sum((item.qty_ordered - item.qty_received) * item.unit_price))
        .join(PurchaseOrder, PurchaseOrder.id == item.purchase_order_id)
        .where(PurchaseOrder.organization_id == org, PurchaseOrder.status.in_(("approved", "partially_received"))))
    return [*cards, _money("Value still to arrive", to_arrive)]


def _sales(db, org):
    cards = _by_status(db, org, SalesOrder, [("draft", "Draft"), ("confirmed", "Reserved"),
                                             ("partially_dispatched", "Part sent"), ("dispatched", "Dispatched")])
    sent = db.scalar(select(func.sum(SalesOrderItem.qty_dispatched * SalesOrderItem.unit_price))
                     .where(SalesOrderItem.organization_id == org))
    return [*cards, _money("Value of goods sent", sent)]


def _approvals(db, org):
    return _by_status(db, org, WriteOffRequest, [("pending", "Waiting"), ("approved", "Approved"),
                                                 ("rejected", "Rejected")])


def _counts(db, org):
    return _by_status(db, org, StockCount, [("counting", "Being counted"), ("submitted", "Waiting for approval"),
                                            ("approved", "Approved")])


def _reports(db, org):
    return [_card("Active products", count(db, Product, org, Product.is_active)),
            _card("Products in stock", _holding(db, org, StockBalance.product_id)), _stock_value(db, org)]


def _stock(db, org):
    rows = stock_summary_query(org).subquery()
    found = dict(db.execute(select(rows.c.status, func.count()).group_by(rows.c.status)).all())
    low = db.scalar(select(func.count()).select_from(low_stock_query(org).subquery()))
    return [_card("All products", sum(found.values()), status=""), _card("Low stock", low, status="low_stock"),
            _card("Out of stock", found.get("out_of_stock", 0), status="out_of_stock"), _stock_value(db, org)]


def _operation(*types):
    """Cards for one operations screen: its own entries today and this week."""
    def cards(db, org):
        def since(days):
            return count(db, StockMovement, org, StockMovement.movement_type.in_(types),
                         StockMovement.created_at >= _since(days))
        return [_card("Entries in the last 24 hours", since(1)), _card("Entries in the last 7 days", since(7)),
                _card("Products in stock", _holding(db, org, StockBalance.product_id))]
    return cards


def _movements(db, org):
    return [_card("Entries in the last 24 hours", count(db, StockMovement, org, StockMovement.created_at >= _since(1))),
            _card("Entries in the last 7 days", count(db, StockMovement, org, StockMovement.created_at >= _since(7))),
            _card("Reversed lines", count(db, StockMovement, org, StockMovement.movement_type == "reversal"))]


def _products(db, org):
    return [_card("Active products", count(db, Product, org, Product.is_active)),
            _card("Inactive", count(db, Product, org, ~Product.is_active)),
            _card("Without a unit cost", count(db, Product, org, Product.unit_cost.is_(None), Product.is_active)),
            _stock_value(db, org)]


def _warehouses(db, org):
    locations = count(db, Location, org, live_locations(org))
    empty = max(0, locations - _holding(db, org, StockBalance.location_id))
    return [_card("Warehouses", count(db, Warehouse, org, Warehouse.is_active)), _card("Locations", locations),
            _card("Empty locations", empty), _stock_value(db, org)]


def _users(db, org):
    roles = dict(db.execute(select(Role.name, func.count()).join(user_roles, user_roles.c.role_id == Role.id)
                            .join(User, User.id == user_roles.c.user_id)
                            .where(Role.organization_id == org, User.is_active).group_by(Role.name)).all())
    return [_card("Admins", roles.get("Admin", 0)), _card("Managers", roles.get("Manager", 0)),
            _card("Staff", roles.get("Staff", 0)), _card("Deactivated", count(db, User, org, ~User.is_active))]


def _activity(db, org):
    return [_card("Actions in the last 24 hours", count(db, AuditLog, org, AuditLog.created_at >= _since(1))),
            _card("Actions in the last 7 days", count(db, AuditLog, org, AuditLog.created_at >= _since(7)))]


PAGES = {"transfers": _transfers, "purchases": _purchases, "sales": _sales, "approvals": _approvals,
         "counts": _counts, "reports": _reports, "stock": _stock, "receipts": _operation("receipt", "opening", "customer_return"),
         "deliveries": _operation("dispatch", "supplier_return"),
         "adjustments": _operation("damage", "expiry", "loss", "count_adjustment"),
         "movements": _movements, "products": _products, "warehouses": _warehouses, "users": _users,
         "activity": _activity}


def for_page(db: Session, org_id: int, page: str) -> list[dict]:
    if page not in PAGES:
        raise not_found("Page")
    return PAGES[page](db, org_id)
