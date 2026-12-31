from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.errors import AppError, not_found
from ..core.security import hash_password
from .catalog import audit
from ..models import Organization, Permission, Role, Unit, User, role_permissions, user_roles
from .catalog import add_default_warehouse

PERMISSIONS = {
    "stock.view": "See stock and reports",
    "stock.move": "Receive, dispatch, transfer, return",
    "stock.adjust": "Opening stock, write-offs, reversals",
    "catalog.manage": "Warehouses, locations, products",
    "users.manage": "Add users",
    "orders.manage": "Suppliers, purchase orders, sales orders",
    "count.approve": "Approve stock counts",
}
ROLES = {
    "Admin": list(PERMISSIONS),
    "Manager": ["stock.view", "stock.move", "stock.adjust", "catalog.manage", "orders.manage", "count.approve"],
    "Staff": ["stock.view", "stock.move"],
}


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(func.lower(User.email) == email.lower()))


def add_user(db: Session, org_id: int, full_name: str, email: str, password: str, role_id: int) -> User:
    if get_user_by_email(db, email):
        raise AppError("This email is already registered", 409)
    user = User(organization_id=org_id, full_name=full_name, email=email.lower(), password_hash=hash_password(password))
    db.add(user)
    db.flush()
    db.execute(user_roles.insert().values(organization_id=org_id, user_id=user.id, role_id=role_id))
    return user


def register_organization(db: Session, org_name: str, full_name: str, email: str, password: str) -> User:
    db.execute(insert(Permission).values(
        [{"code": c, "description": d} for c, d in PERMISSIONS.items()]).on_conflict_do_nothing())
    perm_ids = dict(db.execute(select(Permission.code, Permission.id)).all())
    org = Organization(name=org_name)
    db.add(org)
    db.flush()
    roles = {name: Role(organization_id=org.id, name=name) for name in ROLES}
    db.add_all(roles.values())
    db.add_all(Unit(organization_id=org.id, code=c, name=n)
               for c, n in (("PCS", "Piece"), ("KG", "Kilogram"), ("L", "Litre"), ("BOX", "Box")))
    add_default_warehouse(db, org.id)
    db.flush()
    db.execute(role_permissions.insert(), [
        {"organization_id": org.id, "role_id": roles[r].id, "permission_id": perm_ids[c]}
        for r, codes in ROLES.items() for c in codes])
    try:
        user = add_user(db, org.id, full_name, email, password, roles["Admin"].id)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise AppError("This email is already registered", 409) from error
    return user


def edit_user(db: Session, actor, user_id: int, body) -> dict:
    """Deactivate, change role or reset password. Nobody can lock out or demote themselves,
    so a company always keeps at least the admin who is doing the change."""
    target = db.scalar(select(User).where(User.organization_id == actor.org_id, User.id == user_id).with_for_update())
    if not target:
        raise not_found("User")
    if target.id == actor.id:
        raise AppError("Ask another admin to change your account. Use Change password for your own password.", 409)
    changes = {}
    if body.is_active is not None and body.is_active != target.is_active:
        target.is_active = changes["active"] = body.is_active
    if body.password:
        target.password_hash = hash_password(body.password)
        target.recovery_hash = None  # whoever had the old code cannot use it any more
        changes["password"] = "reset"
    if body.role:
        role_id = db.scalar(select(Role.id).where(Role.organization_id == actor.org_id, Role.name == body.role))
        db.execute(user_roles.update().where(user_roles.c.user_id == target.id).values(role_id=role_id))
        changes["role"] = body.role
    if changes:
        audit(db, actor.org_id, actor.id, "update", target, None, {"name": target.full_name, **changes})
    db.commit()
    return {"id": target.id}
