"""Editing master data. Renames flow everywhere (rows are joined by id).
Deactivating is refused while stock or open work still depends on the record. Nothing is hard-deleted."""
from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.errors import AppError, not_found
from ..core.security import CurrentUser
from ..models import (AuditLog, Category, Location, Product, PurchaseOrder, PurchaseOrderItem, SalesOrder, SalesOrderItem,
                      StockBalance, StockCount, StockMovement, Supplier, Transfer, TransferItem, Unit, Warehouse,
                      WriteOffRequest)
from . import capacity

OPEN_PO = ("draft", "approved", "partially_received")
OPEN_SO = ("draft", "confirmed", "partially_dispatched")


def audit(db: Session, org_id: int, user_id: int, action: str, row, old: dict | None, new: dict | None = None):
    kind = type(row).__name__.lower()
    name = getattr(row, "name", None)
    db.add(AuditLog(organization_id=org_id, user_id=user_id, action=f"{kind}.{action}", entity_type=kind,
                    entity_id=row.id, old_values=old, new_values=new if new is not None else {"name": name}))


def category_id_for(db: Session, org_id: int, name: str | None) -> int | None:
    """Categories are created the first time they are typed."""
    if not name:
        return None
    found = db.scalar(select(Category.id).where(Category.organization_id == org_id, func.lower(Category.name) == name.lower()))
    if found:
        return found
    category = Category(organization_id=org_id, name=name)
    db.add(category)
    db.flush()
    return category.id


def _locked(db: Session, model, org_id: int, item_id: int):
    row = db.scalar(select(model).where(model.organization_id == org_id, model.id == item_id).with_for_update())
    if not row:
        raise not_found(model.__name__)
    return row


def _apply(db: Session, user: CurrentUser, row, changes: dict):
    changes = {k: v for k, v in changes.items() if v is not None or k in ("location_id", "address", "unit_cost", "barcode", "category_id", "email", "phone")}
    old = {k: getattr(row, k) for k in changes if getattr(row, k) != changes[k]}
    for key, value in changes.items():
        setattr(row, key, value)
    if old:
        as_text = lambda d: {k: v if isinstance(v, (bool, type(None))) else str(v) for k, v in d.items()}
        audit(db, user.org_id, user.id, "update", row, as_text(old), as_text({k: changes[k] for k in old}))
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise AppError("Another record already uses this value", 409) from error
    return {"id": row.id}


def _check_locations_empty(db: Session, org_id: int, ids: list[int]) -> None:
    if db.scalar(select(StockBalance.product_id).where(
            StockBalance.organization_id == org_id, StockBalance.location_id.in_(ids), StockBalance.on_hand > 0).limit(1)):
        raise AppError("Stock is still stored here. Transfer or remove it first.", 409)
    if db.scalar(select(Transfer.id).where(
            Transfer.organization_id == org_id, Transfer.status == "in_transit",
            or_(Transfer.from_location_id.in_(ids), Transfer.to_location_id.in_(ids))).limit(1)):
        raise AppError("A transfer to or from here is still in transit. Receive it first.", 409)
    if db.scalar(select(StockCount.id).where(
            StockCount.organization_id == org_id, StockCount.location_id.in_(ids),
            StockCount.status.in_(("counting", "submitted"))).limit(1)):
        raise AppError("A stock count is open here. Finish or cancel it first.", 409)
    if db.scalar(select(WriteOffRequest.id).where(
            WriteOffRequest.organization_id == org_id, WriteOffRequest.location_id.in_(ids),
            WriteOffRequest.status == "pending").limit(1)):
        raise AppError("A write-off here is waiting for approval. Approve or reject it first.", 409)


def add_default_warehouse(db: Session, org_id: int) -> None:
    """The place stock goes when nothing else is chosen. No capacity, so no limit."""
    warehouse = Warehouse(organization_id=org_id, code="DEFAULT", name="Default warehouse", is_default=True)
    db.add(warehouse)
    db.flush()
    db.add(Location(organization_id=org_id, warehouse_id=warehouse.id, code="DEFAULT", name="Default location"))


def _refuse_default(warehouse) -> None:
    if warehouse.is_default:
        raise AppError("The default warehouse and its location are built in and cannot be changed.", 409)


def next_code(db: Session, model, prefix: str, *where, column=None, width: int = 1) -> str:
    """The next free number after the highest one in use: WH-1, WH-2, ..."""
    column = model.code if column is None else column
    codes = db.scalars(select(column).where(column.startswith(prefix), *where))
    numbers = [int(code[len(prefix):]) for code in codes if code[len(prefix):].isdigit()]
    return f"{prefix}{max(numbers, default=0) + 1:0{width}d}"


def check_location(db: Session, org_id: int, location_id: int | None) -> None:
    if location_id and not db.scalar(select(Location.id).where(
            Location.organization_id == org_id, Location.id == location_id, Location.is_active)):
        raise not_found("Active location")


def forget_location(db: Session, org_id: int, ids: list[int]) -> None:
    """Products kept at a location being deleted go back to the default one."""
    db.execute(update(Product).where(Product.organization_id == org_id, Product.location_id.in_(ids))
               .values(location_id=None))


def create_warehouse(db: Session, user: CurrentUser, body):
    total = body.capacity
    code = body.code or next_code(db, Warehouse, "WH-", Warehouse.organization_id == user.org_id)
    warehouse = Warehouse(organization_id=user.org_id, code=code, **body.model_dump(exclude={"capacity", "code"}))
    db.add(warehouse)
    try:
        db.flush()
        if total is not None:
            capacity.set_total(db, warehouse, total)
            warehouse.capacity = total
        audit(db, user.org_id, user.id, "create", warehouse, None)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise AppError("A warehouse with this code exists", 409) from error
    return {"id": warehouse.id}


def create_location(db: Session, user: CurrentUser, body):
    warehouse = capacity.lock_warehouse(db, user.org_id, body.warehouse_id)
    if not warehouse or not warehouse.is_active:
        raise not_found("Active warehouse")
    _refuse_default(warehouse)
    amount = capacity.add_location(db, user, warehouse, body.capacity)
    code = body.code or next_code(db, Location, "LOC-", Location.organization_id == user.org_id,
                                  Location.warehouse_id == warehouse.id)
    location = Location(organization_id=user.org_id, capacity=amount, code=code,
                        **body.model_dump(exclude={"capacity", "code"}))
    db.add(location)
    try:
        db.flush()
        audit(db, user.org_id, user.id, "create", location, None)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise AppError("This warehouse already has that code", 409) from error
    return {"id": location.id}


def _location_and_warehouse(db: Session, org_id: int, location_id: int):
    """Lock order is always warehouse, then location."""
    warehouse_id = db.scalar(select(Location.warehouse_id).where(
        Location.organization_id == org_id, Location.id == location_id))
    if warehouse_id is None:
        raise not_found("Location")
    warehouse = capacity.lock_warehouse(db, org_id, warehouse_id)
    return _locked(db, Location, org_id, location_id), warehouse


def edit_warehouse(db: Session, user: CurrentUser, item_id: int, changes: dict):
    warehouse = _locked(db, Warehouse, user.org_id, item_id)
    _refuse_default(warehouse)
    if changes.get("is_active") is False and warehouse.is_active:
        locations = db.scalars(select(Location).where(
            Location.organization_id == user.org_id, Location.warehouse_id == warehouse.id)
            .order_by(Location.id).with_for_update()).all()
        _check_locations_empty(db, user.org_id, [loc.id for loc in locations])
        if db.scalar(select(PurchaseOrder.id).where(
                PurchaseOrder.organization_id == user.org_id, PurchaseOrder.warehouse_id == warehouse.id,
                PurchaseOrder.status.in_(OPEN_PO)).limit(1)):
            raise AppError("This warehouse has open purchase orders. Receive or cancel them first.", 409)
    total = changes.get("capacity")
    if total is not None and total != warehouse.capacity:
        capacity.set_total(db, warehouse, total)
    return _apply(db, user, warehouse, changes)


def edit_location(db: Session, user: CurrentUser, item_id: int, changes: dict):
    location, warehouse = _location_and_warehouse(db, user.org_id, item_id)
    _refuse_default(warehouse)
    if changes.get("is_active") is False and location.is_active:
        if location.is_main and warehouse.capacity is not None:
            raise AppError("The main location cannot be switched off. It holds the warehouse's free capacity.", 409)
        _check_locations_empty(db, user.org_id, [location.id])
    new = changes.get("capacity")
    if new is not None and (warehouse.capacity is None or location.is_main):
        raise AppError("Change the warehouse's capacity instead." if location.is_main
                       else "Set the warehouse's capacity first.", 409)
    if warehouse.capacity is not None and not location.is_main:
        # Only active locations hold space, so switching one off returns it and switching it on takes it again.
        before = location.capacity if location.is_active else 0
        size = location.capacity if new is None else new
        after = size if changes.get("is_active", location.is_active) else 0
        if after != before:
            if changes.get("is_active", location.is_active):
                capacity.fits(db, location, after)
            capacity.take(db, warehouse, after - before)
    return _apply(db, user, location, changes)


def edit_product(db: Session, user: CurrentUser, item_id: int, changes: dict):
    product = _locked(db, Product, user.org_id, item_id)
    org = user.org_id
    unit_id = changes.get("unit_id")
    if unit_id and unit_id != product.unit_id:
        if not db.scalar(select(Unit.id).where(Unit.organization_id == org, Unit.id == unit_id)):
            raise not_found("Unit")
        used = any(db.scalar(select(m.id).where(m.organization_id == org, m.product_id == product.id).limit(1))
                   for m in (StockMovement, PurchaseOrderItem, SalesOrderItem))
        if used:
            raise AppError("The unit cannot change after the product has been used. Create a new product.", 409)
    if changes.get("is_active") is False and product.is_active:
        if db.scalar(select(StockBalance.product_id).where(
                StockBalance.organization_id == org, StockBalance.product_id == product.id,
                StockBalance.on_hand > 0).limit(1)):
            raise AppError("This product still has stock. Dispatch or write it off first.", 409)
        open_work = (
            select(TransferItem.id).join(Transfer, Transfer.id == TransferItem.stock_transfer_id).where(
                TransferItem.organization_id == org, TransferItem.product_id == product.id,
                Transfer.status == "in_transit"),
            select(PurchaseOrderItem.id).join(PurchaseOrder, PurchaseOrder.id == PurchaseOrderItem.purchase_order_id).where(
                PurchaseOrderItem.organization_id == org, PurchaseOrderItem.product_id == product.id,
                PurchaseOrder.status.in_(OPEN_PO)),
            select(SalesOrderItem.id).join(SalesOrder, SalesOrder.id == SalesOrderItem.sales_order_id).where(
                SalesOrderItem.organization_id == org, SalesOrderItem.product_id == product.id,
                SalesOrder.status.in_(OPEN_SO)),
        )
        if any(db.scalar(q.limit(1)) for q in open_work):
            raise AppError("This product is on an open order or transfer. Finish or cancel it first.", 409)
    check_location(db, org, changes.get("location_id"))
    if "category" in changes:
        changes["category_id"] = category_id_for(db, org, changes.pop("category"))
    return _apply(db, user, product, changes)


def edit_supplier(db: Session, user: CurrentUser, item_id: int, changes: dict):
    supplier = _locked(db, Supplier, user.org_id, item_id)
    if changes.get("is_active") is False and supplier.is_active and db.scalar(select(PurchaseOrder.id).where(
            PurchaseOrder.organization_id == user.org_id, PurchaseOrder.supplier_id == supplier.id,
            PurchaseOrder.status.in_(OPEN_PO)).limit(1)):
        raise AppError("This supplier has open purchase orders. Receive or cancel them first.", 409)
    return _apply(db, user, supplier, changes)


def delete(db: Session, user: CurrentUser, model, item_id: int, label: str):
    """Only records that were never used can be deleted; the database's foreign keys decide.
    Anything with history has to be deactivated, so old entries keep pointing at something real."""
    if model is Location:
        row, warehouse = _location_and_warehouse(db, user.org_id, item_id)
        _refuse_default(warehouse)
        if warehouse.capacity is not None:
            if row.is_main:
                raise AppError("The main location cannot be deleted. It holds the warehouse's free capacity.", 409)
            if row.is_active:
                capacity.take(db, warehouse, -row.capacity)
        forget_location(db, user.org_id, [row.id])
    else:
        row = _locked(db, model, user.org_id, item_id)
        if model is Warehouse:
            _refuse_default(row)
    audit(db, user.org_id, user.id, "delete", row, {"name": row.name})
    try:
        if model is Warehouse:  # an untouched main location goes with its warehouse
            locations = capacity.locations_of(db, row)
            if len(locations) == 1 and locations[0].is_main:
                forget_location(db, user.org_id, [locations[0].id])
                db.delete(locations[0])
                db.flush()
        db.delete(row)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        hint = "Delete its locations first, or deactivate it." if model is Warehouse else "Deactivate it instead."
        raise AppError(f"This {label} is already used, so it cannot be deleted. {hint}", 409) from error
    return {"id": item_id}
