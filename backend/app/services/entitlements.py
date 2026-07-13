from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Entitlement, User


PAID_PLANS = {
    "supporter_monthly_1_usd",
    "supporter_yearly_10_usd",
}


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def get_active_entitlement(
    db: Session,
    user: User,
    now: datetime,
) -> Entitlement | None:
    now_utc = as_utc(now)
    entitlements = db.scalars(
        select(Entitlement)
        .where(Entitlement.user_id == user.id)
        .order_by(Entitlement.updated_at.desc())
    )
    for entitlement in entitlements:
        if entitlement.plan not in PAID_PLANS:
            continue
        period_end = (
            as_utc(entitlement.current_period_end)
            if entitlement.current_period_end is not None
            else None
        )
        if entitlement.status == "active" and (
            period_end is None or period_end > now_utc
        ):
            return entitlement
        if (
            entitlement.status == "cancelled"
            and period_end is not None
            and period_end > now_utc
        ):
            return entitlement
    return None
