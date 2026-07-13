from datetime import datetime, timedelta

from sqlalchemy import and_, delete, func, or_, select, text
from sqlalchemy.orm import Session

from app.db.models import UsageEvent, User
from app.schemas.usage import UsageResponse
from app.services.entitlements import as_utc, get_active_entitlement


DAILY_RECEIPT_LIMIT = 10
GENERATION_EVENT_TYPE = "receipt_generated"
RESERVATION_EVENT_TYPE = "generation_reserved"
RESERVATION_TTL = timedelta(minutes=5)


class EntitlementRequired(Exception):
    pass


class DailyUsageLimitReached(Exception):
    pass


def utc_day_bounds(now: datetime) -> tuple[datetime, datetime]:
    now_utc = as_utc(now)
    start = now_utc.replace(hour=0, minute=0, second=0, microsecond=0)
    return start, start + timedelta(days=1)


def get_usage_status(db: Session, user: User, now: datetime) -> UsageResponse:
    start, reset_at = utc_day_bounds(now)
    entitlement = get_active_entitlement(db, user, now)
    if entitlement is None:
        return UsageResponse(
            plan=None,
            entitlement_status="inactive",
            limit=0,
            used=0,
            remaining=0,
            reset_at=reset_at,
        )

    used = db.scalar(
        select(func.count())
        .select_from(UsageEvent)
        .where(
            UsageEvent.user_id == user.id,
            UsageEvent.event_type == GENERATION_EVENT_TYPE,
            UsageEvent.created_at >= start,
            UsageEvent.created_at < reset_at,
        )
    )
    used_count = int(used or 0)
    return UsageResponse(
        plan=entitlement.plan,
        entitlement_status=entitlement.status,
        limit=DAILY_RECEIPT_LIMIT,
        used=used_count,
        remaining=max(0, DAILY_RECEIPT_LIMIT - used_count),
        reset_at=reset_at,
    )


def enforce_generation_allowed(
    db: Session,
    user: User,
    now: datetime,
) -> UsageEvent:
    return reserve_generation_slot(db, user, now)


def reserve_generation_slot(
    db: Session,
    user: User,
    now: datetime,
) -> UsageEvent:
    """Atomically reserve one daily slot before generation starts."""
    user_id = user.id
    now_utc = as_utc(now)
    start, reset_at = utc_day_bounds(now_utc)
    stale_before = max(start, now_utc - RESERVATION_TTL)

    # Authentication has already read the user in this session. End that read
    # transaction, then take a write lock before count-and-insert on SQLite.
    db.commit()
    try:
        if db.bind is not None and db.bind.dialect.name == "sqlite":
            db.execute(text("BEGIN IMMEDIATE"))
            locked_user = db.get(User, user_id)
        else:
            locked_user = db.scalar(
                select(User).where(User.id == user_id).with_for_update()
            )
        if locked_user is None:
            raise EntitlementRequired

        entitlement = get_active_entitlement(db, locked_user, now_utc)
        if entitlement is None:
            raise EntitlementRequired

        db.execute(
            delete(UsageEvent).where(
                UsageEvent.user_id == user_id,
                UsageEvent.event_type == RESERVATION_EVENT_TYPE,
                UsageEvent.created_at < stale_before,
            )
        )
        quota_event_count = db.scalar(
            select(func.count())
            .select_from(UsageEvent)
            .where(
                UsageEvent.user_id == user_id,
                UsageEvent.created_at >= start,
                UsageEvent.created_at < reset_at,
                or_(
                    UsageEvent.event_type == GENERATION_EVENT_TYPE,
                    and_(
                        UsageEvent.event_type == RESERVATION_EVENT_TYPE,
                        UsageEvent.created_at >= stale_before,
                    ),
                ),
            )
        )
        if int(quota_event_count or 0) >= DAILY_RECEIPT_LIMIT:
            raise DailyUsageLimitReached

        reservation = UsageEvent(
            user_id=user_id,
            event_type=RESERVATION_EVENT_TYPE,
            plan_at_time=entitlement.plan,
            created_at=now_utc,
        )
        db.add(reservation)
        db.flush()
        db.commit()
        return reservation
    except Exception:
        db.rollback()
        raise


def complete_generation_slot(
    db: Session,
    reservation_id: str,
    receipt_id: str,
) -> None:
    reservation = db.get(UsageEvent, reservation_id)
    if reservation is None or reservation.event_type != RESERVATION_EVENT_TYPE:
        raise ValueError("Generation reservation is invalid")
    reservation.event_type = GENERATION_EVENT_TYPE
    reservation.receipt_id = receipt_id
    db.commit()


def release_generation_slot(db: Session, reservation_id: str) -> None:
    reservation = db.get(UsageEvent, reservation_id)
    if reservation is not None and reservation.event_type == RESERVATION_EVENT_TYPE:
        db.delete(reservation)
        db.commit()
