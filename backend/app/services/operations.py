"""Business actions built on the stock service."""
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.errors import AppError, not_found
from ..core.security import CurrentUser
from ..models import (DispatchItem, GoodsReceiptItem, Location, PurchaseOrder, PurchaseOrderItem, SalesOrder,
                      SalesOrderItem, StockMovement, StockTransaction, Transfer, TransferItem)
from ..schemas import StockRequest, TransferCreate
from . import stock

# action -> (transaction type, movement type, sign, permission)
ACTIONS = {
    "opening": ("opening", "opening", 1, "stock.adjust"),
    "receive": ("receipt", "receipt", 1, "stock.move"),
    "dispatch": ("dispatch", "dispatch", -1, "stock.move"),
    "damage": ("write_off", "damage", -1, "stock.adjust"),
    "expiry": ("write_off", "expiry", -1, "stock.adjust"),
    "loss": ("write_off", "loss", -1, "stock.adjust"),
    "customer_return": ("return", "customer_return", 1, "stock.move"),
    "supplier_return": ("return", "supplier_return", -1, "stock.move"),
}


def apply_action(db: Session, user: CurrentUser, action: str, body: StockRequest, key: str) -> StockTransaction:
    tx_type, movement_type, sign, permission = ACTIONS[action]
    if permission not in user.permissions:
        raise AppError("You do not have permission to do this", 403)
    if permission == "stock.adjust" and not body.reason:
        raise AppError("Please give a reason", 422)
    digest = stock.request_hash({"action": action, **body.model_dump(mode="json")})

    def run():
        stock.check_targets(db, user.org_id, {i.product_id for i in body.items}, {body.location_id})
        changes = [stock.Change(i.product_id, body.location_id, sign * i.quantity, movement_type) for i in body.items]
        return stock.post(db, user, key=key, digest=digest, transaction_type=tx_type, changes=changes, reason=body.reason)

    return stock.commit_or_replay(db, user, key, digest, run)


def reverse(db: Session, user: CurrentUser, transaction_id: int, reason: str, key: str) -> StockTransaction:
    digest = stock.request_hash({"reverse": transaction_id, "reason": reason})

    def run():
        original = db.scalar(select(StockTransaction).where(
            StockTransaction.organization_id == user.org_id, StockTransaction.id == transaction_id))
        if not original:
            raise not_found("Transaction")
        if original.transaction_type in ("reversal", "transfer_ship", "transfer_receive", "count_adjustment"):
            raise AppError("This entry cannot be reversed. Send a transfer back, or count the location again.", 409)
        moves = db.scalars(select(StockMovement).where(
            StockMovement.organization_id == user.org_id, StockMovement.transaction_id == original.id)).all()
        stock.check_targets(db, user.org_id, {m.product_id for m in moves}, {m.location_id for m in moves})
        changes = [stock.Change(m.product_id, m.location_id, -m.quantity, "reversal") for m in moves]
        _undo_order_quantities(db, original)
        return stock.post(db, user, key=key, digest=digest, transaction_type="reversal", changes=changes,
                          reason=reason, reverses_id=original.id)

    return stock.commit_or_replay(db, user, key, digest, run)


def _undo_order_quantities(db: Session, original: StockTransaction) -> None:
    """Reversing a receipt or dispatch also gives the quantity back to its order."""
    if original.goods_receipt_id:
        _undo_receipt(db, original.goods_receipt_id)
    elif original.dispatch_id:
        _undo_dispatch(db, original.dispatch_id)


def _give_back(db: Session, rows, item_model, order_model, line_key: str, parent: str, done: str, amount: str):
    """Subtract each row from its order line. Returns the locked order and every line's remaining total."""
    order = None
    for row in rows:
        item = db.get(item_model, getattr(row, line_key))
        order = order or db.get(order_model, getattr(item, parent), with_for_update=True)
        db.refresh(item)
        setattr(item, done, getattr(item, done) - getattr(row, amount))
    db.flush()
    totals = db.scalars(select(getattr(item_model, done)).where(getattr(item_model, parent) == order.id)).all()
    return order, totals


def _undo_receipt(db: Session, receipt_id: int) -> None:
    rows = db.scalars(select(GoodsReceiptItem).where(GoodsReceiptItem.goods_receipt_id == receipt_id)).all()
    order, received = _give_back(db, rows, PurchaseOrderItem, PurchaseOrder, "purchase_order_item_id",
                                 "purchase_order_id", "qty_received", "qty_accepted")
    order.status = "partially_received" if any(received) else "approved"


def _undo_dispatch(db: Session, dispatch_id: int) -> None:
    rows = db.scalars(select(DispatchItem).where(DispatchItem.dispatch_id == dispatch_id)).all()
    order, sent = _give_back(db, rows, SalesOrderItem, SalesOrder, "sales_order_item_id", "sales_order_id",
                             "qty_dispatched", "quantity")
    if order.status != "cancelled":  # stock is free again; reserve it once more before dispatching
        order.status = "partially_dispatched" if any(sent) else "confirmed"


def create_transfer(db: Session, user: CurrentUser, body: TransferCreate, key: str) -> StockTransaction:
    """Create and ship in one step: stock leaves the source and is 'in transit' until received."""
    digest = stock.request_hash({"transfer": body.model_dump(mode="json")})
    if body.from_location_id == body.to_location_id:
        raise AppError("Choose two different locations", 422)

    def run():
        product_ids = {i.product_id for i in body.items}
        stock.check_targets(db, user.org_id, product_ids, {body.from_location_id, body.to_location_id})
        transfer = Transfer(
            organization_id=user.org_id, transfer_number=f"TR-{uuid4().hex[:10].upper()}",
            from_location_id=body.from_location_id, to_location_id=body.to_location_id,
            status="in_transit", requested_by=user.id, shipped_at=datetime.now(timezone.utc))
        db.add(transfer)
        db.flush()
        for i in body.items:
            db.add(TransferItem(organization_id=user.org_id, stock_transfer_id=transfer.id,
                                product_id=i.product_id, qty_requested=i.quantity, qty_shipped=i.quantity))
        changes = [stock.Change(i.product_id, body.from_location_id, -i.quantity, "transfer_out") for i in body.items]
        return stock.post(db, user, key=key, digest=digest, transaction_type="transfer_ship",
                          changes=changes, transfer_id=transfer.id)

    return stock.commit_or_replay(db, user, key, digest, run)


def _open_transfer(db: Session, user: CurrentUser, transfer_id: int):
    transfer = db.scalar(select(Transfer).where(
        Transfer.organization_id == user.org_id, Transfer.id == transfer_id).with_for_update())
    if not transfer:
        raise not_found("Transfer")
    if transfer.status != "in_transit":
        raise AppError(f"This transfer is already {transfer.status}", 409)
    items = db.scalars(select(TransferItem).where(
        TransferItem.organization_id == user.org_id, TransferItem.stock_transfer_id == transfer.id)).all()
    return transfer, items


def _outstanding(item):
    return item.qty_shipped - item.qty_received - item.qty_lost


def receive_transfer(db: Session, user: CurrentUser, transfer_id: int, key: str, wanted=None) -> StockTransaction:
    """Receive everything outstanding, or the given parts. Lost goods are recorded and never enter stock again."""
    lines = None if wanted is None else {w.product_id: (w.received, w.lost) for w in wanted}
    digest = stock.request_hash({"receive_transfer": transfer_id, "items": lines})

    def run():
        transfer, items = _open_transfer(db, user, transfer_id)
        # A location may have been switched off while goods were on the way; still allow receiving.
        if not db.get(Location, transfer.to_location_id, with_for_update={"read": True}):
            raise not_found("Location")
        by_product = {i.product_id: i for i in items}
        parts = lines if lines is not None else {i.product_id: (_outstanding(i), 0) for i in items}
        changes, lost_any = [], False
        for product_id, (received, lost) in parts.items():
            item = by_product.get(product_id)
            if not item or received + lost > _outstanding(item):
                raise AppError("Received and lost cannot be more than what is still on the way", 409)
            item.qty_received += received
            item.qty_lost += lost
            lost_any = lost_any or bool(lost)
            if received:
                changes.append(stock.Change(product_id, transfer.to_location_id, received, "transfer_in"))
        if not changes and not lost_any:
            raise AppError("Enter what arrived or what was lost", 422)
        if not any(_outstanding(i) for i in items):
            transfer.status = "received"
            transfer.received_at = datetime.now(timezone.utc)
        return stock.post(db, user, key=key, digest=digest, transaction_type="transfer_receive", changes=changes,
                          transfer_id=transfer.id, reason="Some goods lost on the way" if lost_any else None)

    return stock.commit_or_replay(db, user, key, digest, run)


def cancel_transfer(db: Session, user: CurrentUser, transfer_id: int, key: str) -> StockTransaction:
    """Whatever has not arrived or been marked lost goes back to where it came from."""
    digest = stock.request_hash({"cancel_transfer": transfer_id})

    def run():
        transfer, items = _open_transfer(db, user, transfer_id)
        changes = [stock.Change(i.product_id, transfer.from_location_id, _outstanding(i), "transfer_in")
                   for i in items if _outstanding(i)]
        transfer.status = "cancelled"
        return stock.post(db, user, key=key, digest=digest, transaction_type="transfer_receive",
                          changes=changes, transfer_id=transfer.id, reason="Transfer cancelled", check_space=False)

    return stock.commit_or_replay(db, user, key, digest, run)
