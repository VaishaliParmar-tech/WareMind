import secrets

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core import security
from ..core.config import get_settings
from ..core.database import get_db
from ..core.errors import AppError
from ..models import Role, User, user_roles
from ..schemas import CurrentPassword, Login, PasswordChange, Register, ResetPassword, UserCreate, UserEdit
from ..services import accounts
from ..services import catalog as rules

router = APIRouter(prefix="/api", tags=["accounts"])


def profile(u: security.CurrentUser) -> dict:
    return {"id": u.id, "email": u.email, "full_name": u.full_name, "roles": u.roles,
            "permissions": sorted(u.permissions), "has_recovery_code": u.has_recovery_code}


def session_for(db: Session, user: User) -> dict:
    # Token and profile together, so the browser needs one request to log in.
    return {"token": security.create_token(user), "user": profile(security.load_current_user(db, user))}


@router.post("/auth/register", status_code=201)
def register(body: Register, db: Session = Depends(get_db)):
    if not get_settings().allow_registration:
        raise AppError("New sign-ups are switched off. Ask your administrator for an account.", 403)
    user = accounts.register_organization(db, body.organization_name, body.full_name, body.email, body.password)
    return session_for(db, user)


@router.post("/auth/login")
def login(body: Login, db: Session = Depends(get_db)):
    email = body.email.lower()
    security.check_login_rate(email)
    user = accounts.get_user_by_email(db, email)
    if not user or not user.is_active or not security.verify_password(body.password, user.password_hash):
        security.record_login_failure(email)
        raise AppError("Wrong email or password", 401)
    security.clear_login_failures(email)
    return session_for(db, user)


@router.get("/auth/me")
def me(user: security.CurrentUser = Depends(security.current_user)):
    return profile(user)


def _check_password(user, password: str, row: User) -> None:
    security.check_login_rate(user.email)
    if not security.verify_password(password, row.password_hash):
        security.record_login_failure(user.email)
        raise AppError("The current password is wrong", 400)


def _plain(code: str) -> str:
    return "".join(c for c in code.upper() if c.isalnum())


# Checked when there is no code to check, so the reply takes as long either way.
_NO_CODE = security.hash_password(secrets.token_hex(8))


@router.post("/auth/recovery-code")
def new_recovery_code(body: CurrentPassword, user=Depends(security.current_user), db: Session = Depends(get_db)):
    """A one-time code to keep somewhere safe. Shown once; only its hash is stored."""
    row = db.get(User, user.id, with_for_update=True)
    _check_password(user, body.current_password, row)
    raw = secrets.token_hex(8).upper()
    row.recovery_hash = security.hash_password(raw)
    rules.audit(db, user.org_id, user.id, "recovery_code", row, None, {"name": row.full_name})
    db.commit()
    return {"code": "-".join(raw[i:i + 4] for i in range(0, 16, 4))}


@router.post("/auth/reset-password")
def reset_password(body: ResetPassword, db: Session = Depends(get_db)):
    email = body.email.lower()
    limit = f"reset:{email}"  # counted apart from log-in, which may already be locked
    security.check_login_rate(limit)
    user = accounts.get_user_by_email(db, email)
    row = db.get(User, user.id, with_for_update=True, populate_existing=True) if user else None
    usable = bool(row and row.is_active and row.recovery_hash)
    matches = security.verify_password(_plain(body.code), row.recovery_hash if usable else _NO_CODE)
    if not (usable and matches):
        security.record_login_failure(limit)
        raise AppError("That email and recovery code do not match", 400)
    security.clear_login_failures(limit)
    security.clear_login_failures(email)
    row.password_hash = security.hash_password(body.new_password)
    row.recovery_hash = None
    rules.audit(db, row.organization_id, row.id, "password_reset", row, None, {"name": row.full_name})
    db.commit()
    return session_for(db, row)


@router.get("/users")
def list_users(user=Depends(security.require("users.manage")), db: Session = Depends(get_db)):
    rows = db.execute(
        select(User.id, User.full_name, User.email, User.is_active, Role.name.label("role"))
        .join(user_roles, user_roles.c.user_id == User.id).join(Role, Role.id == user_roles.c.role_id)
        .where(User.organization_id == user.org_id).order_by(User.full_name)).mappings()
    return [dict(r) for r in rows]


@router.post("/users", status_code=201)
def create_user(body: UserCreate, user=Depends(security.require("users.manage")), db: Session = Depends(get_db)):
    role_id = db.scalar(select(Role.id).where(Role.organization_id == user.org_id, Role.name == body.role))
    try:
        new = accounts.add_user(db, user.org_id, body.full_name, body.email, body.password, role_id)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise AppError("This email is already registered", 409) from error
    return {"id": new.id}


@router.patch("/users/{user_id}")
def edit_user(user_id: int, body: UserEdit, user=Depends(security.require("users.manage")), db: Session = Depends(get_db)):
    return accounts.edit_user(db, user, user_id, body)


@router.post("/auth/password")
def change_password(body: PasswordChange, user=Depends(security.current_user), db: Session = Depends(get_db)):
    row = db.get(User, user.id, with_for_update=True)
    _check_password(user, body.current_password, row)
    row.password_hash = security.hash_password(body.new_password)
    rules.audit(db, user.org_id, user.id, "password_change", row, None, {"name": row.full_name})
    db.commit()
    return session_for(db, row)  # a fresh token keeps this browser signed in
