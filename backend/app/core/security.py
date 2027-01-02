import hashlib
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Permission, Role, User, role_permissions, user_roles
from .config import get_settings
from .database import get_db
from .errors import AppError

bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    raw = password.encode()
    return len(raw) <= 72 and bcrypt.checkpw(raw, hashed.encode())


def _password_mark(user: User) -> str:
    """Part of the token, so changing a password signs out every other session."""
    return hashlib.sha256(user.password_hash.encode()).hexdigest()[:16]


def create_token(user: User) -> str:
    s = get_settings()
    exp = datetime.now(timezone.utc) + timedelta(minutes=s.token_minutes)
    return jwt.encode({"sub": str(user.id), "pw": _password_mark(user), "exp": exp}, s.secret_key, algorithm="HS256")


class CurrentUser:
    def __init__(self, user: User, roles: list[str], permissions: set[str]):
        self.id = user.id
        self.org_id = user.organization_id
        self.email = user.email
        self.full_name = user.full_name
        self.roles = roles
        self.permissions = permissions
        self.has_recovery_code = user.recovery_hash is not None


def load_current_user(db: Session, user: User) -> CurrentUser:
    rows = db.execute(
        select(Role.name, Permission.code)
        .select_from(user_roles)
        .join(Role, Role.id == user_roles.c.role_id)
        .outerjoin(role_permissions, role_permissions.c.role_id == Role.id)
        .outerjoin(Permission, Permission.id == role_permissions.c.permission_id)
        .where(user_roles.c.user_id == user.id)
    ).all()
    return CurrentUser(user, sorted({r for r, _ in rows}), {p for _, p in rows if p})


def current_user(
    request: Request, cred: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)
) -> CurrentUser:
    try:
        payload = jwt.decode(cred.credentials, get_settings().secret_key, algorithms=["HS256"])
        user = db.get(User, int(payload["sub"]))
    except (AttributeError, jwt.PyJWTError, KeyError, ValueError):
        user = None
    # Read from the database each request, so deactivating a user takes effect at once.
    if user is None or not user.is_active or payload.get("pw") != _password_mark(user):
        raise AppError("Please log in again", 401)
    request.state.org_id = user.organization_id  # read after the reply by low-stock alerts
    return load_current_user(db, user)


def require(permission: str):
    def check(user: CurrentUser = Depends(current_user)) -> CurrentUser:
        if permission not in user.permissions:
            raise AppError("You do not have permission to do this", 403)
        return user

    return check


_failures: dict[str, deque] = defaultdict(deque)


def check_login_rate(email: str, limit: int = 5, window: int = 300) -> None:
    """In-memory limit: per process only. Move to a shared store if you run several servers."""
    q = _failures[email]
    while q and q[0] < time.monotonic() - window:
        q.popleft()
    if len(q) >= limit:
        raise AppError("Too many failed attempts. Try again in a few minutes.", 429)


def record_login_failure(email: str) -> None:
    _failures[email].append(time.monotonic())


def clear_login_failures(email: str) -> None:
    _failures.pop(email, None)
