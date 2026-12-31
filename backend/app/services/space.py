"""How full a location is. Each product says how much capacity one of its units takes, so kilograms, boxes
and pieces can share a location (the "capacity key figure" idea used by large warehouse systems)."""
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..core.errors import AppError
from ..models import Location, Product, StockBalance


def used(db: Session, org_id: int, location_ids) -> dict[int, Decimal]:
    rows = db.execute(
        select(StockBalance.location_id, func.sum(StockBalance.on_hand * Product.space_per_unit))
        .join(Product, Product.id == StockBalance.product_id)
        .where(StockBalance.organization_id == org_id, StockBalance.location_id.in_(location_ids))
        .group_by(StockBalance.location_id)).all()
    return dict(rows)


def text(value: Decimal) -> str:
    return f"{value.quantize(Decimal('0.0001')).normalize():f}"


def require_room(db: Session, org_id: int, incoming: list[tuple[int, int, Decimal]]) -> None:
    """Refuse stock that does not fit. `incoming` is (product_id, location_id, quantity).
    Call before locking balances; the caller already holds a share lock on the locations."""
    location_ids = sorted({loc for _, loc, _ in incoming})
    limited = {r.id: r for r in db.execute(
        select(Location.id, Location.name, Location.capacity)
        .where(Location.organization_id == org_id, Location.id.in_(location_ids), Location.capacity.is_not(None)))}
    if not limited:
        return
    for location_id in sorted(limited):  # two deliveries to the same place must be checked one after the other
        db.execute(select(func.pg_advisory_xact_lock(location_id)))
    sizes = dict(db.execute(select(Product.id, Product.space_per_unit).where(
        Product.organization_id == org_id, Product.id.in_({p for p, _, _ in incoming}))).all())
    now = used(db, org_id, list(limited))
    for location_id, location in limited.items():
        needed = sum(sizes[p] * q for p, loc, q in incoming if loc == location_id)
        free = location.capacity - now.get(location_id, 0)
        if needed > free:
            raise AppError(f"Not enough space in {location.name}: {text(max(free, Decimal(0)))} free, "
                           f"{text(needed)} needed.", 409)
