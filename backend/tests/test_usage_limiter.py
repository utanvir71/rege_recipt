from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.db.models import Base, Entitlement, Receipt, UsageEvent, User
from app.db.session import create_database_engine
from app.services.usage_limiter import (
    DailyUsageLimitReached,
    EntitlementRequired,
    complete_generation_slot,
    enforce_generation_allowed,
    get_usage_status,
    release_generation_slot,
    reserve_generation_slot,
)


def make_user(db: Session, email: str = "paid@example.com") -> User:
    user = User(email=email, password_hash="not-used")
    db.add(user)
    db.flush()
    return user


def activate_user(db: Session, user: User, now: datetime) -> None:
    db.add(
        Entitlement(
            user_id=user.id,
            plan="supporter_monthly_1_usd",
            status="active",
            provider="lemon_squeezy",
            current_period_end=now + timedelta(days=30),
        )
    )
    db.commit()


def add_usage_events(db: Session, user: User, count: int, created_at: datetime) -> None:
    db.add_all(
        [
            UsageEvent(
                user_id=user.id,
                event_type="receipt_generated",
                plan_at_time="supporter_monthly_1_usd",
                created_at=created_at,
            )
            for _ in range(count)
        ]
    )
    db.commit()


def test_paid_user_starts_with_ten_remaining(
    session_factory: sessionmaker[Session],
):
    now = datetime(2026, 7, 14, 15, 30, tzinfo=UTC)
    with session_factory() as db:
        user = make_user(db)
        activate_user(db, user, now)

        status = get_usage_status(db, user, now)

        assert status.plan == "supporter_monthly_1_usd"
        assert status.entitlement_status == "active"
        assert status.limit == 10
        assert status.used == 0
        assert status.remaining == 10
        assert status.reset_at == datetime(2026, 7, 15, tzinfo=UTC)


def test_ten_events_exhaust_quota_and_eleventh_is_blocked(
    session_factory: sessionmaker[Session],
):
    now = datetime(2026, 7, 14, 15, 30, tzinfo=UTC)
    with session_factory() as db:
        user = make_user(db)
        activate_user(db, user, now)
        add_usage_events(db, user, 10, now)

        status = get_usage_status(db, user, now)

        assert status.used == 10
        assert status.remaining == 0
        with pytest.raises(DailyUsageLimitReached):
            enforce_generation_allowed(db, user, now)


def test_usage_resets_at_start_of_each_utc_day(
    session_factory: sessionmaker[Session],
):
    now = datetime(2026, 7, 14, 0, 0, 1, tzinfo=UTC)
    with session_factory() as db:
        user = make_user(db)
        activate_user(db, user, now)
        add_usage_events(db, user, 10, now - timedelta(seconds=2))

        reservation = enforce_generation_allowed(db, user, now)
        status = get_usage_status(db, user, now)

        assert reservation.event_type == "generation_reserved"
        assert status.used == 0
        assert status.remaining == 10
        assert status.reset_at == datetime(2026, 7, 15, tzinfo=UTC)


def test_failed_entitlement_does_not_create_usage(
    session_factory: sessionmaker[Session],
):
    now = datetime(2026, 7, 14, tzinfo=UTC)
    with session_factory() as db:
        user = make_user(db)
        db.commit()

        with pytest.raises(EntitlementRequired):
            enforce_generation_allowed(db, user, now)

        count = db.scalar(
            select(func.count()).select_from(UsageEvent).where(
                UsageEvent.user_id == user.id
            )
        )
        assert count == 0


def test_usage_endpoint_returns_authenticated_users_status(
    client: TestClient,
    session_factory: sessionmaker[Session],
):
    register = client.post(
        "/api/auth/register",
        json={"email": "paid@example.com", "password": "password123"},
    )
    token = register.json()["access_token"]
    now = datetime.now(UTC)
    with session_factory() as db:
        user = db.scalar(select(User).where(User.email == "paid@example.com"))
        assert user is not None
        activate_user(db, user, now)

    response = client.get(
        "/api/usage/me", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["plan"] == "supporter_monthly_1_usd"
    assert response.json()["remaining"] == 10


def test_concurrent_requests_cannot_reserve_an_eleventh_slot(tmp_path: Path):
    database_path = tmp_path / "quota.db"
    settings = Settings(
        _env_file=None,
        database_url=f"sqlite:///{database_path}",
    )
    engine = create_database_engine(settings)
    Base.metadata.create_all(engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    now = datetime(2026, 7, 14, 15, 30, tzinfo=UTC)
    with factory() as db:
        user = make_user(db)
        user_id = user.id
        activate_user(db, user, now)
        add_usage_events(db, user, 9, now)

    barrier = Barrier(2)

    def attempt_reservation() -> str | None:
        with factory() as db:
            user = db.get(User, user_id)
            assert user is not None
            barrier.wait()
            try:
                reservation = reserve_generation_slot(db, user, now)
            except DailyUsageLimitReached:
                return None
            return reservation.id

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _index: attempt_reservation(), range(2)))

    assert sum(result is not None for result in results) == 1
    with factory() as db:
        quota_events = db.scalar(
            select(func.count()).select_from(UsageEvent).where(
                UsageEvent.user_id == user_id,
                UsageEvent.event_type.in_(
                    ["receipt_generated", "generation_reserved"]
                ),
            )
        )
        assert quota_events == 10
    engine.dispose()


def test_reservation_can_be_completed_or_released(
    session_factory: sessionmaker[Session],
):
    now = datetime(2026, 7, 14, 15, 30, tzinfo=UTC)
    with session_factory() as db:
        user = make_user(db)
        activate_user(db, user, now)
        completed_reservation = reserve_generation_slot(db, user, now)
        receipt = Receipt(
            user_id=user.id,
            raw_input="A test rant",
            generated_json="{}",
            layout_type="receipt",
            format_name="Test Receipt",
            generation_provider="template_fallback",
        )
        db.add(receipt)
        db.flush()

        complete_generation_slot(db, completed_reservation.id, receipt.id)

        assert get_usage_status(db, user, now).used == 1
        released_reservation = reserve_generation_slot(db, user, now)
        released_id = released_reservation.id

        release_generation_slot(db, released_id)

        assert db.get(UsageEvent, released_id) is None
