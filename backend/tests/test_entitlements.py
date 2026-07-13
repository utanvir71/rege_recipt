from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Entitlement, User
from app.services.entitlements import get_active_entitlement


def make_user(db: Session, email: str = "paid@example.com") -> User:
    user = User(email=email, password_hash="not-used")
    db.add(user)
    db.flush()
    return user


def add_entitlement(
    db: Session,
    user: User,
    *,
    plan: str,
    status: str,
    current_period_end: datetime | None = None,
) -> Entitlement:
    entitlement = Entitlement(
        user_id=user.id,
        plan=plan,
        status=status,
        provider="lemon_squeezy",
        current_period_end=current_period_end,
    )
    db.add(entitlement)
    db.commit()
    return entitlement


@pytest.mark.parametrize(
    "plan",
    ["supporter_monthly_1_usd", "supporter_yearly_10_usd"],
)
def test_monthly_and_yearly_active_entitlements_are_eligible(
    session_factory: sessionmaker[Session], plan: str
):
    now = datetime(2026, 7, 14, 12, tzinfo=UTC)
    with session_factory() as db:
        user = make_user(db)
        expected = add_entitlement(
            db,
            user,
            plan=plan,
            status="active",
            current_period_end=now + timedelta(days=30),
        )

        actual = get_active_entitlement(db, user, now)

        assert actual is not None
        assert actual.id == expected.id


def test_cancelled_entitlement_is_active_only_until_period_end(
    session_factory: sessionmaker[Session],
):
    period_end = datetime(2026, 7, 20, tzinfo=UTC)
    with session_factory() as db:
        user = make_user(db)
        add_entitlement(
            db,
            user,
            plan="supporter_monthly_1_usd",
            status="cancelled",
            current_period_end=period_end,
        )

        before_end = get_active_entitlement(
            db, user, period_end - timedelta(seconds=1)
        )
        at_end = get_active_entitlement(db, user, period_end)

        assert before_end is not None
        assert at_end is None


def test_unpaid_user_has_no_active_entitlement(
    session_factory: sessionmaker[Session],
):
    with session_factory() as db:
        user = make_user(db)
        db.commit()

        assert get_active_entitlement(db, user, datetime.now(UTC)) is None


def test_usage_endpoint_rejects_anonymous_requests(client: TestClient):
    response = client.get("/api/usage/me")

    assert response.status_code == 401
