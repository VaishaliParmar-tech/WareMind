"""Low-stock emails. Runs after the reply has been sent, so it never slows or breaks a stock action."""
import logging

from fastapi import BackgroundTasks, Request
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ..core import email
from ..core.config import get_settings
from ..core.database import SessionLocal
from ..models import Permission, Product, Role, User, role_permissions, user_roles
from . import alert_email
from .reports import low_stock_query

log = logging.getLogger("waremind")


def watch_stock(request: Request, background: BackgroundTasks):
    """Added to the routers that can change stock."""
    if request.method == "POST" and email.enabled():
        background.add_task(_after, request)


def _after(request: Request):
    org_id = getattr(request.state, "org_id", None)
    if org_id:
        with SessionLocal() as db:
            check_low_stock(db, org_id)


def _recipients(db: Session, org_id: int) -> list[str]:
    """Everyone who may correct stock: Admins and Managers."""
    return list(db.scalars(
        select(User.email).distinct()
        .join(user_roles, user_roles.c.user_id == User.id).join(Role, Role.id == user_roles.c.role_id)
        .join(role_permissions, role_permissions.c.role_id == Role.id)
        .join(Permission, Permission.id == role_permissions.c.permission_id)
        .where(User.organization_id == org_id, User.is_active, Permission.code == "stock.adjust")))


def _newly_low(db: Session, org_id: int) -> list:
    """Mark products that just became low, and clear the mark on those that recovered."""
    low = select(low_stock_query(org_id).subquery().c.sku)
    mine = Product.organization_id == org_id
    db.execute(update(Product).where(mine, Product.low_alerted, Product.sku.not_in(low)).values(low_alerted=False))
    # One statement marks and returns, so two requests at once cannot both report the same product.
    found = db.execute(update(Product).where(mine, ~Product.low_alerted, Product.sku.in_(low))
                       .values(low_alerted=True).returning(Product.id, Product.name, Product.sku)).all()
    db.commit()
    return found


def check_low_stock(db: Session, org_id: int) -> None:
    found = _newly_low(db, org_id)
    if not found:
        return
    rows = db.execute(low_stock_query(org_id).where(Product.id.in_([p.id for p in found]))).all()
    try:
        email.send(_recipients(db, org_id), f"Low stock: {len(rows)} product{'s' if len(rows) != 1 else ''} to restock",
                   alert_email.text(rows), alert_email.html(rows, get_settings().render_external_url))
    except Exception as error:  # the next stock change tries again
        log.warning("low-stock email not sent: %s", getattr(error, "code", error))
        db.execute(update(Product).where(Product.id.in_([p.id for p in found])).values(low_alerted=False))
        db.commit()
