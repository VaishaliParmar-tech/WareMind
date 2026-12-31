"""Staff ask to write stock off; a manager approves before anything changes."""
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.errors import AppError, not_found
from ..core.security import CurrentUser
from ..models import WriteOffRequest
from . import stock
from .orders import log


def request(db: Session, user: CurrentUser, body, key: str):
    def existing():
        return db.scalars(select(WriteOffRequest).where(
            WriteOffRequest.organization_id == user.org_id, WriteOffRequest.request_key == key)).all()

    wanted = {(i.product_id, body.location_id, body.kind, i.quantity) for i in body.items}
    found = existing()
    if not found:
        stock.check_targets(db, user.org_id, {i.product_id for i in body.items}, {body.location_id})
        rows = [WriteOffRequest(organization_id=user.org_id, product_id=i.product_id, location_id=body.location_id,
                                kind=body.kind, quantity=i.quantity, reason=body.reason, request_key=key,
                                requested_by=user.id) for i in body.items]
        db.add_all(rows)
        db.flush()
        log(db, user, "writeoff.request", rows[0], f"{len(rows)} line(s), {body.kind}")
        db.commit()
        return {"ids": [r.id for r in rows]}
    if {(r.product_id, r.location_id, r.kind, r.quantity) for r in found} != wanted:
        raise AppError("This request key was already used for something else", 409)
    return {"ids": [r.id for r in found]}


def _pending(db: Session, user: CurrentUser, request_id: int) -> WriteOffRequest:
    row = db.scalar(select(WriteOffRequest).where(
        WriteOffRequest.organization_id == user.org_id, WriteOffRequest.id == request_id).with_for_update())
    if not row:
        raise not_found("Request")
    if row.status != "pending":
        raise AppError(f"This request is already {row.status}", 409)
    return row


def _decide(user: CurrentUser, row: WriteOffRequest, status: str):
    row.status, row.decided_by, row.decided_at = status, user.id, datetime.now(timezone.utc)


def approve(db: Session, user: CurrentUser, request_id: int, key: str):
    digest = stock.request_hash({"writeoff": request_id})

    def run():
        row = _pending(db, user, request_id)
        # An admin may be the only person who can approve, so only they may approve their own request.
        if row.requested_by == user.id and "users.manage" not in user.permissions:
            raise AppError("Someone else has to approve your own request", 403)
        stock.check_targets(db, user.org_id, {row.product_id}, {row.location_id})
        _decide(user, row, "approved")
        log(db, user, "writeoff.approve", row, row.reason)
        return stock.post(db, user, key=key, digest=digest, transaction_type="write_off",
                          changes=[stock.Change(row.product_id, row.location_id, -row.quantity, row.kind)],
                          reason=row.reason)

    return stock.commit_or_replay(db, user, key, digest, run)


def reject(db: Session, user: CurrentUser, request_id: int):
    row = _pending(db, user, request_id)
    _decide(user, row, "rejected")
    log(db, user, "writeoff.reject", row, row.reason)
    db.commit()
    return {"id": row.id}
