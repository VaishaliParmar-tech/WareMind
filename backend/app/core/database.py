from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from .config import get_settings

engine = create_engine(get_settings().database_url, pool_size=10, max_overflow=10, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_db():
    """One session per request. Anything not committed is rolled back on close."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
