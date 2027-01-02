"""A warehouse's capacity is shared by its locations. The main location holds whatever is not given to another one,
so: main = total - sum of the other active locations. Every change locks the warehouse row first.
A location can never be made smaller than what it already holds (see space.py)."""
from decimal import ROUND_UP, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.errors import AppError
from ..core.security import CurrentUser
from ..models import Location, Warehouse
from . import space


def lock_warehouse(db: Session, org_id: int, warehouse_id: int) -> Warehouse | None:
    return db.scalar(select(Warehouse).where(Warehouse.organization_id == org_id, Warehouse.id == warehouse_id)
                     .with_for_update())


def locations_of(db: Session, warehouse: Warehouse) -> list[Location]:
    return list(db.scalars(select(Location).where(
        Location.organization_id == warehouse.organization_id, Location.warehouse_id == warehouse.id)
        .order_by(Location.id).with_for_update().execution_options(populate_existing=True)))


def _main(locations: list[Location]) -> Location:
    return next(loc for loc in locations if loc.is_main)


def fits(db: Session, location: Location, capacity: Decimal) -> None:
    held = space.used(db, location.organization_id, [location.id]).get(location.id, 0)
    if capacity < held:
        raise AppError(f"{location.name} already holds {space.text(held)}. Move stock out first.", 409)


def take(db: Session, warehouse: Warehouse, amount: Decimal) -> None:
    """Move space from the main location to another one (a negative amount gives it back)."""
    main = _main(locations_of(db, warehouse))
    if amount > main.capacity:
        raise AppError(f"Only {space.text(main.capacity)} capacity is free in this warehouse.", 409)
    if amount > 0:
        fits(db, main, main.capacity - amount)
    main.capacity -= amount


def set_total(db: Session, warehouse: Warehouse, total: Decimal) -> None:
    """Create or resize a warehouse's capacity. The difference goes to or comes from the main location."""
    locations = locations_of(db, warehouse)
    if warehouse.capacity is None:  # first time: everything starts in the main location
        main = next((loc for loc in locations if loc.is_main or loc.code == "MAIN"), None)
        if not main:
            main = Location(organization_id=warehouse.organization_id, warehouse_id=warehouse.id, code="MAIN",
                            name="Main location")
            db.add(main)
        main.is_main, main.is_active = True, True
        db.flush()
        # Other locations start with exactly what they hold; the rest goes to the main location.
        held = space.used(db, warehouse.organization_id, [loc.id for loc in locations if loc is not main])
        for loc in locations:
            loc.capacity = held.get(loc.id, Decimal(0)).quantize(Decimal("0.0001"), ROUND_UP) if loc is not main else None
        main.capacity = total - sum((loc.capacity for loc in locations if loc is not main), Decimal(0))
        if main.capacity < 0:
            raise AppError(f"This warehouse already holds more than {space.text(total)}.", 409)
        fits(db, main, main.capacity)
    else:
        main = _main(locations)
        given = warehouse.capacity - main.capacity
        if total < given:
            raise AppError(f"{space.text(given)} is already given to other locations. Reduce those first.", 409)
        fits(db, main, total - given)
        main.capacity = total - given


def add_location(db: Session, user: CurrentUser, warehouse: Warehouse, amount: Decimal | None) -> Decimal | None:
    """Capacity for a new location, taken from the main location."""
    if warehouse.capacity is None:
        if amount is not None:
            raise AppError("Set the warehouse's capacity first.", 409)
        return None
    if amount is None:
        raise AppError("Enter a capacity for this location.", 422)
    take(db, warehouse, amount)
    return amount
