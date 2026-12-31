"""The dashboard numbers. A warehouse or location filter narrows what happens there;
running low stays company-wide, because reorder points are set per product, not per place."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from ..core.query import count
from ..models import Location, Product, StockBalance, StockMovement, Transfer, Warehouse
from .reports import live_locations, low_stock_query, movement_query, places

IN = ("opening", "receipt", "customer_return")
OUT = ("dispatch", "supplier_return", "damage", "expiry", "loss")


def _week(db: Session, org_id: int, inside, tz_offset: int) -> list[dict]:
    """Entries per day in the viewer's time zone. Counted, not summed: units differ per product."""
    shift = timedelta(minutes=tz_offset)
    today = (datetime.now(timezone.utc) + shift).date()
    days = [today - timedelta(days=n) for n in range(6, -1, -1)]
    start = datetime.combine(days[0], datetime.min.time(), timezone.utc) - shift
    day = func.date(func.timezone("UTC", StockMovement.created_at) + shift)
    counted = db.execute(
        select(day, func.count().filter(StockMovement.movement_type.in_(IN)),
               func.count().filter(StockMovement.movement_type.in_(OUT)))
        .where(StockMovement.organization_id == org_id, StockMovement.created_at >= start,
               StockMovement.location_id.in_(inside))
        .group_by(day)).all()
    by_day = {d: (i, o) for d, i, o in counted}
    return [{"date": d.isoformat(), "in": by_day.get(d, (0, 0))[0], "out": by_day.get(d, (0, 0))[1]} for d in days]


def _space(db: Session, org_id: int, warehouse_id: int | None, location_id: int | None) -> list[dict]:
    """Capacity and space used: per warehouse, or per location once a warehouse or location is chosen."""
    used = (select(StockBalance.location_id, func.sum(StockBalance.on_hand * Product.space_per_unit).label("used"))
            .join(Product, Product.id == StockBalance.product_id)
            .where(StockBalance.organization_id == org_id).group_by(StockBalance.location_id).subquery())
    narrowed = bool(warehouse_id or location_id)
    key = (Location.id, Location.name) if narrowed else (Warehouse.id, Warehouse.name)
    size = Location.capacity if narrowed else Warehouse.capacity
    q = (select(key[0].label("id"), key[1].label("name"), size.label("capacity"),
                func.coalesce(func.sum(used.c.used), 0).label("used"))
         .select_from(Location).join(Warehouse, Warehouse.id == Location.warehouse_id)
         .outerjoin(used, used.c.location_id == Location.id)
         .where(Location.id.in_(places(org_id, warehouse_id, location_id)), live_locations(org_id), size.is_not(None))
         .group_by(*key, size).order_by(key[1]))
    return [dict(r) for r in db.execute(q).mappings()]


def _counts(db: Session, org_id: int, inside, narrowed: bool) -> dict:
    there = [live_locations(org_id), Location.id.in_(inside)]
    moving = [Transfer.status == "in_transit"]
    if narrowed:
        moving.append(or_(Transfer.from_location_id.in_(inside), Transfer.to_location_id.in_(inside)))
        products = db.scalar(select(func.count(func.distinct(StockBalance.product_id))).where(
            StockBalance.organization_id == org_id, StockBalance.location_id.in_(inside), StockBalance.on_hand > 0))
    else:
        products = count(db, Product, org_id, Product.is_active)
    return {"products": products, "locations": count(db, Location, org_id, *there),
            "warehouses": count(db, Warehouse, org_id, Warehouse.is_active),
            "in_transit": count(db, Transfer, org_id, *moving)}


def overview(db: Session, org_id: int, tz_offset: int, warehouse_id: int | None, location_id: int | None) -> dict:
    inside = places(org_id, warehouse_id, location_id)
    narrowed = bool(warehouse_id or location_id)
    # count(*) over() gives the total in the same query as the first 8 rows
    low = [dict(r) for r in db.execute(
        low_stock_query(org_id).add_columns(func.count().over().label("total"))
        .order_by(text("available"), Product.name).limit(8)).mappings()]
    # No total count here: counting the whole history on every dashboard load is wasted time.
    recent = movement_query(org_id).where(StockMovement.location_id.in_(inside))
    return {
        **_counts(db, org_id, inside, narrowed),
        "week": _week(db, org_id, inside, tz_offset),
        "space": _space(db, org_id, warehouse_id, location_id),
        "low_stock_count": low[0]["total"] if low else 0,
        "low_stock": low,
        "recent": [dict(r) for r in db.execute(recent.order_by(StockMovement.id.desc()).limit(8)).mappings()],
    }
