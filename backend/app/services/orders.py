"""Purchase orders, sales orders and stock counts. Stock itself changes only through services/stock.py."""
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import delete, select, tuple_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.errors import AppError, not_found
from ..core.security import CurrentUser
from ..models import (AuditLog, Dispatch, DispatchItem, GoodsReceipt, GoodsReceiptItem, Location, Product, PurchaseOrder,
                      PurchaseOrderItem, Reservation, SalesOrder, SalesOrderItem, StockBalance, StockCount,
                      StockCountItem, Supplier, Warehouse)
from . import stock


def number(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:10].upper()}"


def log(db: Session, user: CurrentUser, action: str, row, reference: str):
    db.add(AuditLog(organization_id=user.org_id, user_id=user.id, action=action, entity_type=type(row).__name__.lower(),
                    entity_id=row.id, new_values={"name": reference}))


def locked(db: Session, model, user: CurrentUser, item_id: int):
    row = db.scalar(select(model).where(model.organization_id == user.org_id, model.id == item_id).with_for_update())
    if not row:
        raise not_found("Record")
    return row


def commit(db: Session):
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise AppError("This conflicts with an existing record. Refresh and try again.", 409) from error


def active_products(db: Session, user: CurrentUser, ids: set[int]):
    found = set(db.scalars(select(Product.id).where(
        Product.organization_id == user.org_id, Product.id.in_(ids), Product.is_active)
        .order_by(Product.id).with_for_update(read=True)))
    if found != ids:
        raise AppError("A product is missing or inactive", 409)


def set_lines(db: Session, user: CurrentUser, item_model, parent: str, order_id: int, items) -> None:
    """Replace an order's lines. Shared by creating and editing, for purchases and sales."""
    db.execute(delete(item_model).where(getattr(item_model, parent) == order_id))
    db.add_all(item_model(organization_id=user.org_id, product_id=i.product_id, qty_ordered=i.quantity,
                          unit_price=i.unit_price, **{parent: order_id}) for i in items)


# ---------- purchasing

def _check_purchase(db: Session, user: CurrentUser, body):
    active_products(db, user, {i.product_id for i in body.items})
    for model, item_id, label in ((Supplier, body.supplier_id, "supplier"), (Warehouse, body.warehouse_id, "warehouse")):
        if not db.scalar(select(model.id).where(model.organization_id == user.org_id, model.id == item_id,
                                                model.is_active).with_for_update(read=True)):
            raise not_found(f"Active {label}")


def create_purchase(db: Session, user: CurrentUser, body):
    _check_purchase(db, user, body)
    order = PurchaseOrder(organization_id=user.org_id, po_number=number("PO"), supplier_id=body.supplier_id,
                          warehouse_id=body.warehouse_id, expected_date=body.expected_date, created_by=user.id)
    db.add(order)
    db.flush()
    set_lines(db, user, PurchaseOrderItem, "purchase_order_id", order.id, body.items)
    log(db, user, "purchase.create", order, order.po_number)
    commit(db)
    return {"id": order.id}


def set_purchase_status(db: Session, user: CurrentUser, order_id: int, action: str):
    order = locked(db, PurchaseOrder, user, order_id)
    target, allowed = {"approve": ("approved", ("draft",)), "cancel": ("cancelled", ("draft", "approved"))}[action]
    if order.status != target:
        if order.status not in allowed:
            raise AppError(f"A {order.status.replace('_', ' ')} order cannot be changed this way", 409)
        order.status = target
        if action == "approve":
            order.ordered_at = datetime.now(timezone.utc)
        log(db, user, f"purchase.{action}", order, order.po_number)
        commit(db)
    return {"id": order.id}


def edit_purchase(db: Session, user: CurrentUser, order_id: int, body):
    order = locked(db, PurchaseOrder, user, order_id)
    if order.status != "draft":
        raise AppError("Only a draft order can be edited", 409)
    _check_purchase(db, user, body)
    order.supplier_id, order.warehouse_id, order.expected_date = body.supplier_id, body.warehouse_id, body.expected_date
    set_lines(db, user, PurchaseOrderItem, "purchase_order_id", order.id, body.items)
    log(db, user, "purchase.edit", order, order.po_number)
    commit(db)
    return {"id": order.id}


def receive_purchase(db: Session, user: CurrentUser, order_id: int, body, key: str):
    """Accepted goods enter stock. Rejected goods are only recorded, so they stay outstanding."""
    digest = stock.request_hash({"po_receive": order_id, **body.model_dump(mode="json")})

    def run():
        order = locked(db, PurchaseOrder, user, order_id)
        if order.status not in ("approved", "partially_received"):
            raise AppError("Only an approved order can be received", 409)
        stock.check_targets(db, user.org_id, {i.product_id for i in body.items}, {body.location_id})
        if db.get(Location, body.location_id).warehouse_id != order.warehouse_id:
            raise AppError("Choose a location in the order's warehouse", 422)
        items = {i.product_id: i for i in db.scalars(select(PurchaseOrderItem).where(
            PurchaseOrderItem.purchase_order_id == order.id))}
        receipt = GoodsReceipt(organization_id=user.org_id, receipt_number=number("GR"), purchase_order_id=order.id,
                               location_id=body.location_id, created_by=user.id)
        db.add(receipt)
        db.flush()
        for line in body.items:
            item = items.get(line.product_id)
            if not item or line.quantity > item.qty_ordered - item.qty_received:
                raise AppError("You cannot receive more than is still outstanding on the order", 409)
            item.qty_received += line.quantity
            db.add(GoodsReceiptItem(organization_id=user.org_id, goods_receipt_id=receipt.id,
                                    purchase_order_item_id=item.id, product_id=line.product_id,
                                    qty_accepted=line.quantity, qty_rejected=line.rejected,
                                    reject_reason=line.reject_reason))
        if all(i.qty_received == i.qty_ordered for i in items.values()):
            order.status = "received"
        elif any(i.qty_received for i in items.values()):
            order.status = "partially_received"
        changes = [stock.Change(i.product_id, body.location_id, i.quantity, "receipt") for i in body.items if i.quantity]
        return stock.post(db, user, key=key, digest=digest, transaction_type="receipt", changes=changes,
                          reason=order.po_number, goods_receipt_id=receipt.id)

    return stock.commit_or_replay(db, user, key, digest, run)


# ---------- sales

def create_sale(db: Session, user: CurrentUser, body):
    active_products(db, user, {i.product_id for i in body.items})
    order = SalesOrder(organization_id=user.org_id, order_number=number("SO"), customer_name=body.customer_name,
                       created_by=user.id)
    db.add(order)
    db.flush()
    set_lines(db, user, SalesOrderItem, "sales_order_id", order.id, body.items)
    log(db, user, "sale.create", order, order.order_number)
    commit(db)
    return {"id": order.id}


def edit_sale(db: Session, user: CurrentUser, order_id: int, body):
    order = locked(db, SalesOrder, user, order_id)
    if order.status != "draft":
        raise AppError("Only a draft order can be edited", 409)
    active_products(db, user, {i.product_id for i in body.items})
    order.customer_name = body.customer_name
    set_lines(db, user, SalesOrderItem, "sales_order_id", order.id, body.items)
    log(db, user, "sale.edit", order, order.order_number)
    commit(db)
    return {"id": order.id}


def _items(db: Session, order_id: int):
    return db.scalars(select(SalesOrderItem).where(SalesOrderItem.sales_order_id == order_id)
                      .order_by(SalesOrderItem.product_id)).all()


def _active_reservations(db: Session, item_ids: list[int]):
    return db.scalars(select(Reservation).where(
        Reservation.sales_order_item_id.in_(item_ids), Reservation.status == "active")
        .order_by(Reservation.product_id, Reservation.location_id)).all()


def _free_balances(db: Session, user: CurrentUser, product_ids: list[int]) -> dict:
    """Lock every balance with free stock for these products in ONE query, in the same order stock.post uses."""
    rows = db.scalars(
        select(StockBalance).join(Location, Location.id == StockBalance.location_id)
        .join(Warehouse, Warehouse.id == Location.warehouse_id)
        .where(StockBalance.organization_id == user.org_id, StockBalance.product_id.in_(product_ids),
               StockBalance.available > 0, Location.is_active, Warehouse.is_active)
        .order_by(StockBalance.product_id, StockBalance.location_id).with_for_update(of=StockBalance))
    found = defaultdict(list)
    for balance in rows:
        found[balance.product_id].append(balance)
    return found


def _hold(db: Session, user: CurrentUser, item: SalesOrderItem, balances: list) -> None:
    """Reserve what is still owed on one line, fullest location first."""
    need = item.qty_ordered - item.qty_dispatched
    for balance in sorted(balances, key=lambda b: b.on_hand - b.reserved, reverse=True):
        take = min(need, balance.on_hand - balance.reserved)
        if take <= 0:
            break
        balance.reserved += take
        db.add(Reservation(organization_id=user.org_id, sales_order_item_id=item.id, product_id=item.product_id,
                           location_id=balance.location_id, quantity=take))
        need -= take
    if need:
        db.rollback()
        raise AppError(f"Not enough free stock to reserve this order (short by {need.normalize():f})", 409)


def reserve_sale(db: Session, user: CurrentUser, order_id: int):
    """Hold all outstanding quantity. All or nothing."""
    order = locked(db, SalesOrder, user, order_id)
    if order.status not in ("draft", "confirmed", "partially_dispatched"):
        raise AppError(f"A {order.status} order cannot be reserved", 409)
    items = _items(db, order.id)
    if _active_reservations(db, [i.id for i in items]):
        return {"id": order.id}  # already reserved
    active_products(db, user, {i.product_id for i in items})
    owed = [i for i in items if i.qty_ordered > i.qty_dispatched]
    free = _free_balances(db, user, [i.product_id for i in owed])
    for item in owed:
        _hold(db, user, item, free.get(item.product_id, []))
    if order.status == "draft":
        order.status = "confirmed"
    log(db, user, "sale.reserve", order, order.order_number)
    commit(db)
    return {"id": order.id}


def _release(db: Session, user: CurrentUser, reservations) -> None:
    if not reservations:
        return
    pairs = [(r.product_id, r.location_id) for r in reservations]
    balances = {(b.product_id, b.location_id): b for b in db.scalars(select(StockBalance).where(
        StockBalance.organization_id == user.org_id, tuple_(StockBalance.product_id, StockBalance.location_id).in_(pairs))
        .order_by(StockBalance.product_id, StockBalance.location_id).with_for_update())}
    for r in reservations:
        balances[(r.product_id, r.location_id)].reserved -= r.quantity
        r.status = "released"


def cancel_sale(db: Session, user: CurrentUser, order_id: int):
    order = locked(db, SalesOrder, user, order_id)
    if order.status == "cancelled":
        return {"id": order.id}
    items = _items(db, order.id)
    if order.status == "dispatched":
        raise AppError("Goods already left. Record a customer return instead.", 409)
    # For a partly sent order this cancels only what has not left yet.
    _release(db, user, _active_reservations(db, [i.id for i in items]))
    order.status = "cancelled"
    log(db, user, "sale.cancel", order, order.order_number)
    commit(db)
    return {"id": order.id}


def _amounts_to_send(reservations, lines: dict | None) -> dict:
    """{product_id: quantity} to send now: everything held, or the parts asked for."""
    held = defaultdict(Decimal)
    for r in reservations:
        held[r.product_id] += r.quantity
    if lines is None:
        return dict(held)
    if any(q > held.get(p, 0) for p, q in lines.items()):
        raise AppError("You cannot send more than is reserved for this order", 409)
    return dict(lines)


def _take_from_reservations(db: Session, user: CurrentUser, dispatch: Dispatch, reservations, remaining, items):
    """Turn reserved quantity into dispatch lines and the matching stock changes."""
    changes = []
    for r in reservations:
        take = min(r.quantity, remaining.get(r.product_id, 0))
        if not take:
            continue
        remaining[r.product_id] -= take
        if take == r.quantity:
            r.status = "fulfilled"
        else:  # keep the rest held, and record the part that left
            r.quantity -= take
            db.add(Reservation(organization_id=user.org_id, sales_order_item_id=r.sales_order_item_id,
                               product_id=r.product_id, location_id=r.location_id, quantity=take, status="fulfilled"))
        items[r.sales_order_item_id].qty_dispatched += take
        db.add(DispatchItem(organization_id=user.org_id, dispatch_id=dispatch.id,
                            sales_order_item_id=r.sales_order_item_id, location_id=r.location_id, quantity=take))
        changes.append(stock.Change(r.product_id, r.location_id, -take, "dispatch", release=take))
    if not changes:
        raise AppError("Enter at least one quantity to send", 422)
    return changes


def dispatch_sale(db: Session, user: CurrentUser, order_id: int, key: str, wanted=None):
    """Send everything reserved, or only the quantities in `wanted` ({product_id, quantity})."""
    lines = None if wanted is None else {w.product_id: w.quantity for w in wanted}
    digest = stock.request_hash({"so_dispatch": order_id, "items": lines})

    def run():
        order = locked(db, SalesOrder, user, order_id)
        items = {i.id: i for i in _items(db, order.id)}
        reservations = _active_reservations(db, list(items))
        if order.status not in ("confirmed", "partially_dispatched") or not reservations:
            raise AppError("Reserve the stock before dispatching", 409)
        remaining = _amounts_to_send(reservations, lines)
        used = [r for r in reservations if remaining.get(r.product_id)]
        stock.check_targets(db, user.org_id, {r.product_id for r in used}, {r.location_id for r in used})
        dispatch = Dispatch(organization_id=user.org_id, dispatch_number=number("DN"), sales_order_id=order.id,
                            created_by=user.id)
        db.add(dispatch)
        db.flush()
        changes = _take_from_reservations(db, user, dispatch, reservations, remaining, items)
        sent_all = all(i.qty_dispatched == i.qty_ordered for i in items.values())
        order.status = "dispatched" if sent_all else "partially_dispatched"
        return stock.post(db, user, key=key, digest=digest, transaction_type="dispatch", changes=changes,
                          reason=order.order_number, dispatch_id=dispatch.id)

    # A dispatch that was later reversed must be dispatchable again, so the caller's key decides, not the order.
    return stock.commit_or_replay(db, user, key, digest, run)


# ---------- counting

def start_count(db: Session, user: CurrentUser, location_id: int):
    if not db.scalar(select(Location.id).join(Warehouse, Warehouse.id == Location.warehouse_id).where(
            Location.organization_id == user.org_id, Location.id == location_id, Location.is_active,
            Warehouse.is_active).with_for_update(read=True, of=Location)):
        raise not_found("Active location")
    count = StockCount(organization_id=user.org_id, count_number=number("CNT"), location_id=location_id,
                       created_by=user.id)
    db.add(count)
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        raise AppError("A count is already open for this location", 409) from error
    rows = db.execute(select(StockBalance.product_id, StockBalance.on_hand).where(
        StockBalance.organization_id == user.org_id, StockBalance.location_id == location_id, StockBalance.on_hand > 0))
    db.add_all(StockCountItem(organization_id=user.org_id, stock_count_id=count.id, product_id=p, system_qty=q)
               for p, q in rows)
    log(db, user, "count.start", count, count.count_number)
    commit(db)
    return {"id": count.id}


def submit_count(db: Session, user: CurrentUser, count_id: int, lines):
    count = locked(db, StockCount, user, count_id)
    if count.status != "counting":
        raise AppError(f"This count is already {count.status}", 409)
    items = {i.product_id: i for i in db.scalars(select(StockCountItem).where(StockCountItem.stock_count_id == count.id))}
    given = {line.product_id: line.counted_qty for line in lines}
    if set(items) - set(given):
        raise AppError("Enter a quantity for every product (0 if none found)", 422)
    extra = set(given) - set(items)
    if extra:  # found on the shelf but not expected there
        active_products(db, user, extra)
    for product_id, qty in given.items():
        if product_id in items:
            items[product_id].counted_qty = qty
        else:
            db.add(StockCountItem(organization_id=user.org_id, stock_count_id=count.id, product_id=product_id,
                                  system_qty=Decimal(0), counted_qty=qty))
    count.status = "submitted"
    log(db, user, "count.submit", count, count.count_number)
    commit(db)
    return {"id": count.id}


def approve_count(db: Session, user: CurrentUser, count_id: int, key: str):
    digest = stock.request_hash({"count_approve": count_id})

    def run():
        count = locked(db, StockCount, user, count_id)
        if count.status != "submitted":
            raise AppError(f"Only a submitted count can be approved (this one is {count.status})", 409)
        if count.created_by == user.id and "Admin" not in user.roles:
            raise AppError("Another person must approve your count", 403)
        items = db.scalars(select(StockCountItem).where(StockCountItem.stock_count_id == count.id)).all()
        differences = [i for i in items if i.variance]
        count.status = "approved"
        count.approved_by = user.id
        if differences:
            stock.check_targets(db, user.org_id, {i.product_id for i in differences}, {count.location_id})
        # Apply the difference, not the counted number, so stock moved since counting is kept.
        changes = [stock.Change(i.product_id, count.location_id, i.variance, "count_adjustment") for i in differences]
        log(db, user, "count.approve", count, count.count_number)  # rolled back if the posting fails
        if not changes:
            return None
        return stock.post(db, user, key=key, digest=digest, transaction_type="count_adjustment", changes=changes,
                          reason=count.count_number, stock_count_id=count.id)

    if not stock.find_replay(db, user, key, digest):
        count = db.scalar(select(StockCount).where(StockCount.organization_id == user.org_id, StockCount.id == count_id))
        if count and count.status == "approved":
            return {"id": count_id}
    stock.commit_or_replay(db, user, key, digest, run)
    return {"id": count_id}


def cancel_count(db: Session, user: CurrentUser, count_id: int):
    count = locked(db, StockCount, user, count_id)
    if count.status == "approved":
        raise AppError("An approved count cannot be cancelled", 409)
    if count.status != "cancelled":
        count.status = "cancelled"
        log(db, user, "count.cancel", count, count.count_number)
        commit(db)
    return {"id": count.id}
