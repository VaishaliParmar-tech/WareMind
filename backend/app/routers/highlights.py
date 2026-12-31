from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.errors import AppError
from ..core.security import require
from ..services import highlights as summaries

router = APIRouter(prefix="/api", tags=["highlights"])
NEEDS = {"approvals": "stock.move", "users": "users.manage", "activity": "count.approve"}


@router.get("/highlights/{page}")
def highlights(page: str, user=Depends(require("stock.view")), db: Session = Depends(get_db)):
    if page in NEEDS and NEEDS[page] not in user.permissions:
        raise AppError("You do not have permission to do this", 403)
    return summaries.for_page(db, user.org_id, page)
