"""The ONLY code allowed to change stock. Balance and ledger change together in one transaction."""
import hashlib
import json
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.errors import AppError
from ..core.security import CurrentUser
from ..models import AuditLog, Location, Product, StockBalance, StockMovement, StockTransaction, Warehouse
from . import space


INBOUND = ("opening", "receipt", "transfer_in", "customer_return")


@dataclass(frozen=True)
class Change:
    product_id: int
    location_id: int
    quantity: Decimal  # signed
    movement_type: str
    release: Decimal = Decimal(0)  # reserved stock consumed by this change


def request_hash(data: dict) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()


def find_replay(db: Session, user: CurrentUser, key: str, digest: str) -> StockTransaction | None:
    """A retry with the same key returns the first result. The same key with other data is refused."""
    tx = db.scalar(select(StockTransaction).where(
        StockTransaction.organization_id == user.org_id, StockTransaction.idempotency_key == key))
    if tx and tx.request_hash != digest:
        raise AppError("This request key was already used for a different request", 409)
    return tx


def check_targets(db: Session, org_id: int, product_ids: set[int], location_ids: set[int]) -> None:
    """Products and locations must be active. The share lock stops them being deactivated mid-posting."""
    products = set(db.scalars(select(Product.id).where(
        Product.organization_id == org_id, Product.id.in_(product_ids), Product.is_active)
        .order_by(Product.id).with_for_update(read=True)))
    if products != product_ids:
        raise AppError("A product is missing or inactive", 409)
    locations = set(db.scalars(select(Location.id).join(Warehouse, Warehouse.id == Location.warehouse_id).where(
        Location.organization_id == org_id, Location.id.in_(location_ids), Location.is_active, Warehouse.is_active)
        .order_by(Location.id).with_for_update(read=True, of=Location)))
    if locations != location_ids:
        raise AppError("A location is missing or inactive", 404)


def _locked_balances(db: Session, org_id: int, changes: list[Change]) -> dict:
    """Create any missing balance rows, then lock them in a fixed order so two postings cannot deadlock."""
    pairs = sorted({(c.product_id, c.location_id) for c in changes})
    if pairs:  # a receipt where everything was rejected moves no stock but is still recorded
        db.execute(insert(StockBalance).values(
            [{"organization_id": org_id, "product_id": p, "location_id": loc} for p, loc in pairs]
        ).on_conflict_do_nothing())
    rows = db.scalars(select(StockBalance).where(
        StockBalance.organization_id == org_id,
        tuple_(StockBalance.product_id, StockBalance.location_id).in_(pairs))
        .order_by(StockBalance.product_id, StockBalance.location_id).with_for_update())
    return {(b.product_id, b.location_id): b for b in rows}


def post(db: Session, user: CurrentUser, *, key: str, digest: str, transaction_type: str,
         changes: list[Change], reason: str | None = None, transfer_id: int | None = None,
         reverses_id: int | None = None, check_space: bool = True, **links) -> StockTransaction:
    """Apply stock changes. Does NOT commit: the caller commits, so document updates are included."""
    tx = StockTransaction(
        organization_id=user.org_id, idempotency_key=key, request_hash=digest, transaction_type=transaction_type,
        stock_transfer_id=transfer_id, reverses_transaction_id=reverses_id, reason=reason, created_by=user.id, **links)
    db.add(tx)
    db.flush()  # the unique key is claimed here, so a concurrent retry waits and then fails

    # New goods must fit. Counts, reversals and goods coming back from a cancelled transfer record what is already there.
    incoming = [(c.product_id, c.location_id, c.quantity) for c in changes
                if c.quantity > 0 and c.movement_type in INBOUND]
    if check_space and incoming:
        space.require_room(db, user.org_id, incoming)

    balances = _locked_balances(db, user.org_id, changes)
    for c in changes:
        balance = balances[(c.product_id, c.location_id)]
        new, reserved = balance.on_hand + c.quantity, balance.reserved - c.release
        if new < reserved:
            raise AppError(f"Not enough stock: available {balance.on_hand - balance.reserved:f}, "
                           f"needed {-c.quantity:f}", 409)
        balance.on_hand, balance.reserved = new, reserved
        db.add(StockMovement(
            organization_id=user.org_id, transaction_id=tx.id, product_id=c.product_id,
            location_id=c.location_id, movement_type=c.movement_type, quantity=c.quantity, balance_after=new))
    db.add(AuditLog(organization_id=user.org_id, user_id=user.id, action=f"stock.{transaction_type}",
                    entity_type="stock_transaction", entity_id=tx.id))
    db.flush()
    return tx


def commit_or_replay(db: Session, user: CurrentUser, key: str, digest: str, action) -> StockTransaction:
    """Run `action` once per idempotency key, even when two identical requests arrive together.
    `action` may return None when there was no stock to change."""
    if tx := find_replay(db, user, key, digest):
        return tx
    try:
        tx = action()
        db.commit()
        return tx
    except (IntegrityError, AppError) as error:
        db.rollback()
        if replay := find_replay(db, user, key, digest):
            return replay
        if isinstance(error, AppError):
            raise
        raise AppError("This change conflicts with another one. Refresh and try again.", 409) from error
