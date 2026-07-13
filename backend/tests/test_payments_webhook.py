import hashlib
import hmac
import json
from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import (
    Entitlement,
    LemonSqueezyOrder,
    LemonSqueezySubscription,
    LemonSqueezyWebhookEvent,
    User,
)
from app.core.config import Settings
from app.services.entitlements import get_active_entitlement
from app.services.lemon_squeezy import plan_for_variant


WEBHOOK_SECRET = "test-webhook-secret"


def register_user(client: TestClient, session_factory: sessionmaker[Session]) -> User:
    response = client.post(
        "/api/auth/register",
        json={"email": "buyer@example.com", "password": "password123"},
    )
    assert response.status_code == 201
    with session_factory() as db:
        user = db.scalar(select(User).where(User.email == "buyer@example.com"))
        assert user is not None
        db.expunge(user)
        return user


def subscription_payload(
    user_id: str,
    *,
    subscription_id: str = "subscription-1",
    order_id: str = "order-1",
    event_name: str = "subscription_created",
    status: str = "active",
    variant_id: int = 1001,
    renews_at: str | None = "2026-08-14T00:00:00Z",
    ends_at: str | None = None,
    updated_at: str = "2026-07-14T00:00:00Z",
) -> dict:
    return {
        "meta": {
            "event_name": event_name,
            "custom_data": {"user_id": user_id},
        },
        "data": {
            "type": "subscriptions",
            "id": subscription_id,
            "attributes": {
                "customer_id": 101,
                "order_id": order_id,
                "variant_id": variant_id,
                "status": status,
                "renews_at": renews_at,
                "ends_at": ends_at,
                "created_at": "2026-07-14T00:00:00Z",
                "updated_at": updated_at,
            },
        },
    }


def signed_webhook(
    client: TestClient,
    payload: dict,
    *,
    signature: str | None = None,
):
    raw_body = json.dumps(payload, separators=(",", ":")).encode()
    actual_signature = signature or hmac.new(
        WEBHOOK_SECRET.encode(), raw_body, hashlib.sha256
    ).hexdigest()
    response = client.post(
        "/api/payments/lemonsqueezy/webhook",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Event-Name": payload["meta"]["event_name"],
            "X-Signature": actual_signature,
        },
    )
    return response, raw_body


def test_webhook_rejects_invalid_signature_without_storing_event(
    client: TestClient,
    session_factory: sessionmaker[Session],
):
    payload = subscription_payload("local-user")

    response, _ = signed_webhook(client, payload, signature="invalid")

    assert response.status_code == 401
    with session_factory() as db:
        count = db.scalar(select(func.count()).select_from(LemonSqueezyWebhookEvent))
        assert count == 0


def test_missing_variant_configuration_never_matches_missing_payload():
    settings = Settings(_env_file=None)

    assert plan_for_variant(None, settings) is None


def test_webhook_rejects_signed_non_object_json(
    client: TestClient,
    session_factory: sessionmaker[Session],
):
    raw_body = b"[]"
    signature = hmac.new(
        WEBHOOK_SECRET.encode(), raw_body, hashlib.sha256
    ).hexdigest()

    response = client.post(
        "/api/payments/lemonsqueezy/webhook",
        content=raw_body,
        headers={
            "Content-Type": "application/json",
            "X-Event-Name": "subscription_created",
            "X-Signature": signature,
        },
    )

    assert response.status_code == 400
    with session_factory() as db:
        count = db.scalar(select(func.count()).select_from(LemonSqueezyWebhookEvent))
        assert count == 0


def test_webhook_rejects_invalid_provider_timestamp(
    client: TestClient,
    session_factory: sessionmaker[Session],
):
    user = register_user(client, session_factory)
    payload = subscription_payload(user.id, renews_at="not-a-date")

    response, _ = signed_webhook(client, payload)

    assert response.status_code == 422
    with session_factory() as db:
        count = db.scalar(select(func.count()).select_from(LemonSqueezyWebhookEvent))
        assert count == 0


def test_webhook_rejects_invalid_order_total(
    client: TestClient,
    session_factory: sessionmaker[Session],
):
    user = register_user(client, session_factory)
    payload = {
        "meta": {
            "event_name": "order_created",
            "custom_data": {"user_id": user.id},
        },
        "data": {
            "type": "orders",
            "id": "order-invalid-total",
            "attributes": {
                "customer_id": 101,
                "currency": "USD",
                "total": "not-an-integer",
                "status": "paid",
                "first_order_item": {"variant_id": 1001},
                "updated_at": "2026-07-14T00:00:00Z",
            },
        },
    }

    response, _ = signed_webhook(client, payload)

    assert response.status_code == 422
    with session_factory() as db:
        count = db.scalar(select(func.count()).select_from(LemonSqueezyWebhookEvent))
        assert count == 0


def test_webhook_stores_body_hash_idempotently(
    client: TestClient,
    session_factory: sessionmaker[Session],
):
    user = register_user(client, session_factory)
    payload = subscription_payload(user.id)

    first, raw_body = signed_webhook(client, payload)
    second, _ = signed_webhook(client, payload)

    assert first.status_code == 200
    assert first.json() == {"status": "processed"}
    assert second.status_code == 200
    assert second.json() == {"status": "duplicate"}
    with session_factory() as db:
        events = db.scalars(select(LemonSqueezyWebhookEvent)).all()
        assert len(events) == 1
        assert events[0].provider_event_id == hashlib.sha256(raw_body).hexdigest()
        assert events[0].processed is True


def test_subscription_events_upsert_subscription_and_entitlement(
    client: TestClient,
    session_factory: sessionmaker[Session],
):
    user = register_user(client, session_factory)
    created = subscription_payload(user.id)
    updated = subscription_payload(
        user.id,
        event_name="subscription_updated",
        variant_id=1002,
        renews_at="2027-07-14T00:00:00Z",
        updated_at="2026-07-15T00:00:00Z",
    )

    created_response, _ = signed_webhook(client, created)
    updated_response, _ = signed_webhook(client, updated)

    assert created_response.status_code == 200
    assert updated_response.status_code == 200
    with session_factory() as db:
        subscription = db.scalar(select(LemonSqueezySubscription))
        entitlement = db.scalar(select(Entitlement))
        assert subscription is not None
        assert entitlement is not None
        assert subscription.provider_subscription_id == "subscription-1"
        assert subscription.plan == "supporter_yearly_10_usd"
        assert entitlement.plan == "supporter_yearly_10_usd"
        assert entitlement.status == "active"
        assert entitlement.current_period_end.replace(tzinfo=UTC) == datetime(
            2027, 7, 14, tzinfo=UTC
        )


def test_unknown_variant_deactivates_existing_entitlement(
    client: TestClient,
    session_factory: sessionmaker[Session],
):
    user = register_user(client, session_factory)
    signed_webhook(client, subscription_payload(user.id))
    unsupported = subscription_payload(
        user.id,
        event_name="subscription_updated",
        variant_id=9999,
        updated_at="2026-07-15T00:00:00Z",
    )

    response, _ = signed_webhook(client, unsupported)

    assert response.status_code == 200
    with session_factory() as db:
        subscription = db.scalar(select(LemonSqueezySubscription))
        entitlement = db.scalar(select(Entitlement))
        assert subscription is not None
        assert entitlement is not None
        assert subscription.plan is None
        assert subscription.status == "unsupported_variant"
        assert entitlement.status == "unsupported_variant"
        assert get_active_entitlement(db, user, datetime.now(UTC)) is None


def test_payment_recovery_cannot_reactivate_an_unsupported_variant(
    client: TestClient,
    session_factory: sessionmaker[Session],
):
    user = register_user(client, session_factory)
    signed_webhook(client, subscription_payload(user.id))
    signed_webhook(
        client,
        subscription_payload(
            user.id,
            event_name="subscription_updated",
            variant_id=9999,
            updated_at="2026-07-15T00:00:00Z",
        ),
    )
    recovered = {
        "meta": {"event_name": "subscription_payment_recovered"},
        "data": {
            "type": "subscription-invoices",
            "id": "invoice-recovered-unsupported",
            "attributes": {
                "subscription_id": "subscription-1",
                "status": "paid",
                "updated_at": "2026-07-16T00:00:00Z",
            },
        },
    }

    response, _ = signed_webhook(client, recovered)

    assert response.status_code == 200
    with session_factory() as db:
        entitlement = db.scalar(select(Entitlement))
        assert entitlement is not None
        assert entitlement.status == "unsupported_variant"
        assert get_active_entitlement(db, user, datetime.now(UTC)) is None


def test_cancelled_subscription_keeps_access_until_ends_at(
    client: TestClient,
    session_factory: sessionmaker[Session],
):
    user = register_user(client, session_factory)
    created = subscription_payload(user.id)
    ends_at = datetime.now(UTC) + timedelta(days=7)
    cancelled = subscription_payload(
        user.id,
        event_name="subscription_cancelled",
        status="cancelled",
        renews_at=None,
        ends_at=ends_at.isoformat().replace("+00:00", "Z"),
    )

    signed_webhook(client, created)
    response, _ = signed_webhook(client, cancelled)

    assert response.status_code == 200
    with session_factory() as db:
        stored_user = db.get(User, user.id)
        assert stored_user is not None
        assert get_active_entitlement(db, stored_user, ends_at - timedelta(seconds=1))
        assert get_active_entitlement(db, stored_user, ends_at) is None


def test_payment_failed_revokes_active_entitlement(
    client: TestClient,
    session_factory: sessionmaker[Session],
):
    user = register_user(client, session_factory)
    signed_webhook(client, subscription_payload(user.id))
    failed = {
        "meta": {"event_name": "subscription_payment_failed"},
        "data": {
            "type": "subscription-invoices",
            "id": "invoice-1",
            "attributes": {
                "subscription_id": "subscription-1",
                "customer_id": 101,
                "status": "pending",
                "updated_at": "2026-07-15T00:00:00Z",
            },
        },
    }

    response, _ = signed_webhook(client, failed)

    assert response.status_code == 200
    with session_factory() as db:
        entitlement = db.scalar(select(Entitlement))
        assert entitlement is not None
        assert entitlement.status == "past_due"


def test_stale_subscription_event_cannot_undo_payment_failure(
    client: TestClient,
    session_factory: sessionmaker[Session],
):
    user = register_user(client, session_factory)
    signed_webhook(client, subscription_payload(user.id))
    failed = {
        "meta": {"event_name": "subscription_payment_failed"},
        "data": {
            "type": "subscription-invoices",
            "id": "invoice-failed",
            "attributes": {
                "subscription_id": "subscription-1",
                "status": "pending",
                "updated_at": "2026-07-16T00:00:00Z",
            },
        },
    }
    stale_active = subscription_payload(
        user.id,
        event_name="subscription_updated",
        updated_at="2026-07-15T00:00:00Z",
    )

    signed_webhook(client, failed)
    response, _ = signed_webhook(client, stale_active)

    assert response.status_code == 200
    with session_factory() as db:
        entitlement = db.scalar(select(Entitlement))
        assert entitlement is not None
        assert entitlement.status == "past_due"


@pytest.mark.parametrize(
    "event_name",
    ["subscription_payment_success", "subscription_payment_recovered"],
)
def test_payment_recovery_reactivates_entitlement(
    client: TestClient,
    session_factory: sessionmaker[Session],
    event_name: str,
):
    user = register_user(client, session_factory)
    signed_webhook(client, subscription_payload(user.id))
    failed = {
        "meta": {"event_name": "subscription_payment_failed"},
        "data": {
            "type": "subscription-invoices",
            "id": "invoice-failed",
            "attributes": {
                "subscription_id": "subscription-1",
                "status": "pending",
                "updated_at": "2026-07-15T00:00:00Z",
            },
        },
    }
    recovered = {
        "meta": {"event_name": event_name},
        "data": {
            "type": "subscription-invoices",
            "id": f"invoice-{event_name}",
            "attributes": {
                "subscription_id": "subscription-1",
                "status": "paid",
                "updated_at": "2026-07-16T00:00:00Z",
            },
        },
    }

    signed_webhook(client, failed)
    response, _ = signed_webhook(client, recovered)

    assert response.status_code == 200
    with session_factory() as db:
        entitlement = db.scalar(select(Entitlement))
        assert entitlement is not None
        assert entitlement.status == "active"


def test_order_refund_upserts_order_and_revokes_matching_entitlement(
    client: TestClient,
    session_factory: sessionmaker[Session],
):
    user = register_user(client, session_factory)
    signed_webhook(client, subscription_payload(user.id))
    signed_webhook(
        client,
        subscription_payload(
            user.id,
            subscription_id="subscription-2",
            order_id="order-2",
        ),
    )
    order_created = {
        "meta": {
            "event_name": "order_created",
            "custom_data": {"user_id": user.id},
        },
        "data": {
            "type": "orders",
            "id": "order-1",
            "attributes": {
                "customer_id": 101,
                "currency": "USD",
                "total": 100,
                "status": "paid",
                "first_order_item": {"variant_id": 1001},
                "created_at": "2026-07-14T00:00:00Z",
                "updated_at": "2026-07-14T00:00:00Z",
            },
        },
    }
    order_refunded = deepcopy(order_created)
    order_refunded["meta"]["event_name"] = "order_refunded"
    order_refunded["data"]["attributes"]["status"] = "refunded"
    order_refunded["data"]["attributes"]["updated_at"] = (
        "2026-07-15T00:00:00Z"
    )

    signed_webhook(client, order_created)
    response, _ = signed_webhook(client, order_refunded)

    assert response.status_code == 200
    with session_factory() as db:
        order = db.scalar(select(LemonSqueezyOrder))
        entitlements = {
            entitlement.provider_subscription_id: entitlement
            for entitlement in db.scalars(select(Entitlement))
        }
        assert order is not None
        assert order.status == "refunded"
        assert order.amount_cents == 100
        assert entitlements["subscription-1"].status == "refunded"
        assert entitlements["subscription-2"].status == "active"


def test_newer_refund_cannot_be_undone_by_delayed_subscription_creation(
    client: TestClient,
    session_factory: sessionmaker[Session],
):
    user = register_user(client, session_factory)
    refund = {
        "meta": {
            "event_name": "order_refunded",
            "custom_data": {"user_id": user.id},
        },
        "data": {
            "type": "orders",
            "id": "order-1",
            "attributes": {
                "customer_id": 101,
                "currency": "USD",
                "total": 100,
                "status": "refunded",
                "first_order_item": {"variant_id": 1001},
                "created_at": "2026-07-14T00:00:00Z",
                "updated_at": "2026-07-16T00:00:00Z",
            },
        },
    }
    delayed_subscription = subscription_payload(
        user.id,
        updated_at="2026-07-15T00:00:00Z",
    )

    signed_webhook(client, refund)
    response, _ = signed_webhook(client, delayed_subscription)

    assert response.status_code == 200
    with session_factory() as db:
        entitlement = db.scalar(select(Entitlement))
        assert entitlement is not None
        assert entitlement.status == "refunded"
