"""Small query helpers every list and summary uses. Write them here once."""
from fastapi import Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

Page = Query(1, ge=1)
Size = Query(25, ge=1, le=100)
Search = Query("", max_length=80)


def matches(search: str, *columns):
    """Rows where any column contains the text. % and _ are treated as ordinary characters."""
    return or_(*(c.icontains(search, autoescape=True) for c in columns))


def paged(db: Session, query, order, page: int, size: int) -> dict:
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.execute(query.order_by(*order).limit(size).offset((page - 1) * size)).mappings()
    return {"items": [dict(r) for r in items], "total": total, "page": page, "size": size}


def count(db: Session, model, org_id: int, *where) -> int:
    return db.scalar(select(func.count()).select_from(model).where(model.organization_id == org_id, *where))
