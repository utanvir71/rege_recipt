from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import User
from app.db.session import get_db
from app.schemas.usage import UsageResponse
from app.services.usage_limiter import get_usage_status


router = APIRouter(prefix="/usage", tags=["usage"])


@router.get("/me", response_model=UsageResponse)
def usage_me(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UsageResponse:
    return get_usage_status(db, user, datetime.now(UTC))
