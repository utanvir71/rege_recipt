import hashlib
from datetime import UTC, datetime

import httpx
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import (
    Entitlement,
    LemonSqueezyOrder,
    LemonSqueezySubscription,
    LemonSqueezyWebhookEvent,
    User,
)
from app.schemas.payment import Plan
from app.services.entitlements import PAID_PLANS


LEMON_SQUEEZY_API_URL = "https://api.lemonsqueezy.com/v1"
LEMON_PROVIDER = "lemon_squeezy"


class PaymentConfigurationError(Exception):
    pass


class PaymentProviderError(Exception):
    pass


class WebhookPayloadError(Exception):
    pass


def parse_provider_datetime(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)
    except ValueError as exc:
        raise WebhookPayloadError("Webhook timestamp is invalid") from exc


def require_provider_updated_at(attributes: dict) -> datetime:
    updated_at = parse_provider_datetime(attributes.get("updated_at"))
    if updated_at is None:
        updated_at = parse_provider_datetime(attributes.get("created_at"))
    if updated_at is None:
        raise WebhookPayloadError("Webhook provider timestamp is required")
    return updated_at


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def is_stale_provider_event(
    incoming_updated_at: datetime,
    stored_updated_at: datetime | None,
) -> bool:
    return (
        stored_updated_at is not None
        and as_utc(incoming_updated_at) < as_utc(stored_updated_at)
    )


def require_amount_cents(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise WebhookPayloadError("Webhook order total must be a non-negative integer")
    return value


def plan_for_variant(variant_id: object, settings: Settings) -> Plan | None:
    if variant_id is None:
        return None
    value = str(variant_id)
    monthly_variant = settings.lemon_squeezy_monthly_variant_id
    yearly_variant = settings.lemon_squeezy_yearly_variant_id
    if monthly_variant is not None and value == monthly_variant:
        return "supporter_monthly_1_usd"
    if yearly_variant is not None and value == yearly_variant:
        return "supporter_yearly_10_usd"
    return None


def variant_for_plan(plan: Plan, settings: Settings) -> str:
    variant_id = (
        settings.lemon_squeezy_monthly_variant_id
        if plan == "supporter_monthly_1_usd"
        else settings.lemon_squeezy_yearly_variant_id
    )
    if not variant_id:
        raise PaymentConfigurationError("Lemon Squeezy variant is not configured")
    return variant_id


def numeric_variant_id(variant_id: str) -> int:
    try:
        numeric_id = int(variant_id)
    except ValueError as exc:
        raise PaymentConfigurationError(
            "Lemon Squeezy variant must be a numeric ID"
        ) from exc
    if numeric_id <= 0:
        raise PaymentConfigurationError(
            "Lemon Squeezy variant must be a positive numeric ID"
        )
    return numeric_id


class LemonSqueezyClient:
    def __init__(
        self,
        settings: Settings,
        *,
        transport: httpx.BaseTransport | None = None,
    ):
        self.settings = settings
        self.transport = transport

    def create_checkout(self, user: User, plan: Plan) -> str:
        settings = self.settings
        if settings.lemon_squeezy_api_key is None:
            raise PaymentConfigurationError("Lemon Squeezy API key is not configured")
        if not settings.lemon_squeezy_store_id or not settings.lemon_squeezy_success_url:
            raise PaymentConfigurationError("Lemon Squeezy checkout is not configured")

        variant_id = variant_for_plan(plan, settings)
        enabled_variant_id = numeric_variant_id(variant_id)
        payload = {
            "data": {
                "type": "checkouts",
                "attributes": {
                    "product_options": {
                        "redirect_url": settings.lemon_squeezy_success_url,
                        "enabled_variants": [enabled_variant_id],
                    },
                    "checkout_data": {
                        "email": user.email,
                        "custom": {"user_id": user.id},
                    },
                },
                "relationships": {
                    "store": {
                        "data": {
                            "type": "stores",
                            "id": settings.lemon_squeezy_store_id,
                        }
                    },
                    "variant": {
                        "data": {"type": "variants", "id": variant_id}
                    },
                },
            }
        }
        headers = {
            "Accept": "application/vnd.api+json",
            "Content-Type": "application/vnd.api+json",
            "Authorization": (
                "Bearer "
                f"{settings.lemon_squeezy_api_key.get_secret_value()}"
            ),
        }
        try:
            with httpx.Client(
                base_url=LEMON_SQUEEZY_API_URL,
                headers=headers,
                timeout=10,
                transport=self.transport,
            ) as client:
                response = client.post("/checkouts", json=payload)
                response.raise_for_status()
                checkout_url = response.json()["data"]["attributes"]["url"]
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            raise PaymentProviderError("Unable to create checkout") from exc

        if not isinstance(checkout_url, str) or not checkout_url:
            raise PaymentProviderError("Checkout response did not contain a URL")
        return checkout_url


def webhook_event_id(raw_body: bytes) -> str:
    return hashlib.sha256(raw_body).hexdigest()


def webhook_user_id(payload: dict) -> str | None:
    custom_data = payload.get("meta", {}).get("custom_data", {})
    user_id = custom_data.get("user_id") if isinstance(custom_data, dict) else None
    return str(user_id) if user_id is not None else None


def require_dict(value: object, name: str) -> dict:
    if not isinstance(value, dict):
        raise WebhookPayloadError(f"Webhook {name} must be an object")
    return value


def resolve_subscription_user_id(
    db: Session,
    payload: dict,
    provider_subscription_id: str,
) -> str | None:
    user_id = webhook_user_id(payload)
    if user_id is not None and db.get(User, user_id) is not None:
        return user_id
    existing = db.scalar(
        select(LemonSqueezySubscription).where(
            LemonSqueezySubscription.provider_subscription_id
            == provider_subscription_id
        )
    )
    return existing.user_id if existing is not None else None


def upsert_subscription(
    db: Session,
    payload: dict,
    raw_payload: str,
    settings: Settings,
) -> None:
    data = require_dict(payload.get("data"), "data")
    attributes = require_dict(data.get("attributes"), "attributes")
    provider_subscription_id = str(data.get("id") or "")
    if not provider_subscription_id:
        raise WebhookPayloadError("Subscription id is required")
    provider_updated_at = require_provider_updated_at(attributes)

    subscription = db.scalar(
        select(LemonSqueezySubscription).where(
            LemonSqueezySubscription.provider_subscription_id
            == provider_subscription_id
        )
    )
    if subscription is not None and is_stale_provider_event(
        provider_updated_at, subscription.provider_updated_at
    ):
        return
    user_id = resolve_subscription_user_id(db, payload, provider_subscription_id)
    if user_id is None:
        raise WebhookPayloadError("Subscription is missing a valid local user_id")

    if subscription is None:
        subscription = LemonSqueezySubscription(
            provider_subscription_id=provider_subscription_id,
            user_id=user_id,
        )
        db.add(subscription)

    status = str(attributes.get("status") or "")
    if not status:
        raise WebhookPayloadError("Subscription status is required")
    plan = plan_for_variant(attributes.get("variant_id"), settings)
    renews_at = parse_provider_datetime(attributes.get("renews_at"))
    ends_at = parse_provider_datetime(attributes.get("ends_at"))
    if plan is not None and status == "active" and renews_at is None:
        raise WebhookPayloadError("Active subscription renews_at is required")
    if plan is not None and status == "cancelled" and ends_at is None:
        raise WebhookPayloadError("Cancelled subscription ends_at is required")
    effective_status = status if plan is not None else "unsupported_variant"
    effective_updated_at = provider_updated_at
    provider_order_id = str(attributes.get("order_id") or "")
    refunded_order = db.scalar(
        select(LemonSqueezyOrder).where(
            LemonSqueezyOrder.provider_order_id == provider_order_id,
            LemonSqueezyOrder.status == "refunded",
        )
    )
    if (
        refunded_order is not None
        and refunded_order.provider_updated_at is not None
        and not is_stale_provider_event(
            refunded_order.provider_updated_at, provider_updated_at
        )
    ):
        effective_status = "refunded"
        effective_updated_at = as_utc(refunded_order.provider_updated_at)
    subscription.user_id = user_id
    subscription.provider_order_id = provider_order_id
    subscription.provider_customer_id = str(attributes.get("customer_id") or "")
    subscription.variant_id = str(attributes.get("variant_id") or "")
    subscription.plan = plan
    subscription.status = effective_status
    subscription.renews_at = renews_at
    subscription.ends_at = ends_at
    subscription.provider_updated_at = effective_updated_at
    subscription.raw_payload = raw_payload

    entitlement = db.scalar(
        select(Entitlement).where(
            Entitlement.provider_subscription_id == provider_subscription_id
        )
    )
    if plan is None:
        if entitlement is not None:
            entitlement.status = effective_status
            entitlement.current_period_end = None
        return
    if entitlement is None:
        entitlement = Entitlement(
            user_id=user_id,
            plan=plan,
            status=effective_status,
            provider=LEMON_PROVIDER,
            provider_subscription_id=provider_subscription_id,
        )
        db.add(entitlement)
    entitlement.user_id = user_id
    entitlement.plan = plan
    entitlement.status = effective_status
    entitlement.provider = LEMON_PROVIDER
    entitlement.provider_customer_id = subscription.provider_customer_id
    if effective_status in {"refunded", "unsupported_variant"}:
        entitlement.current_period_end = None
    else:
        entitlement.current_period_end = (
            ends_at if status in {"cancelled", "expired"} else renews_at
        )


def upsert_order(
    db: Session,
    payload: dict,
    raw_payload: str,
    settings: Settings,
    event_name: str,
) -> None:
    data = require_dict(payload.get("data"), "data")
    attributes = require_dict(data.get("attributes"), "attributes")
    provider_order_id = str(data.get("id") or "")
    if not provider_order_id:
        raise WebhookPayloadError("Order id is required")
    provider_updated_at = require_provider_updated_at(attributes)

    order = db.scalar(
        select(LemonSqueezyOrder).where(
            LemonSqueezyOrder.provider_order_id == provider_order_id
        )
    )
    if order is not None and is_stale_provider_event(
        provider_updated_at, order.provider_updated_at
    ):
        return
    if order is None:
        order = LemonSqueezyOrder(provider_order_id=provider_order_id)
        db.add(order)

    item = require_dict(attributes.get("first_order_item"), "first_order_item")
    user_id = webhook_user_id(payload)
    if user_id is not None and db.get(User, user_id) is None:
        user_id = None
    plan = plan_for_variant(item.get("variant_id"), settings)
    order.user_id = user_id or order.user_id
    order.provider_customer_id = str(attributes.get("customer_id") or "")
    order.variant_id = str(item.get("variant_id") or "")
    order.plan = plan
    order.amount_cents = require_amount_cents(attributes.get("total"))
    order.currency = str(attributes.get("currency") or "")
    order.status = str(attributes.get("status") or "")
    order.provider_updated_at = provider_updated_at
    order.raw_payload = raw_payload

    if event_name == "order_refunded":
        subscription = db.scalar(
            select(LemonSqueezySubscription).where(
                LemonSqueezySubscription.provider_order_id == provider_order_id
            )
        )
        if subscription is not None and not is_stale_provider_event(
            provider_updated_at, subscription.provider_updated_at
        ):
            subscription.status = "refunded"
            subscription.provider_updated_at = provider_updated_at
            entitlement = db.scalar(
                select(Entitlement).where(
                    Entitlement.provider_subscription_id
                    == subscription.provider_subscription_id
                )
            )
            if entitlement is not None:
                entitlement.status = "refunded"


def update_entitlement_for_invoice_event(
    db: Session,
    payload: dict,
    event_name: str,
) -> None:
    data = require_dict(payload.get("data"), "data")
    attributes = require_dict(data.get("attributes"), "attributes")
    provider_subscription_id = str(attributes.get("subscription_id") or "")
    if not provider_subscription_id:
        raise WebhookPayloadError("Invoice subscription_id is required")
    provider_updated_at = require_provider_updated_at(attributes)

    subscription = db.scalar(
        select(LemonSqueezySubscription).where(
            LemonSqueezySubscription.provider_subscription_id
            == provider_subscription_id
        )
    )
    entitlement = db.scalar(
        select(Entitlement).where(
            Entitlement.provider_subscription_id == provider_subscription_id
        )
    )
    if subscription is None or entitlement is None:
        raise WebhookPayloadError("Invoice subscription is unknown")
    if is_stale_provider_event(
        provider_updated_at, subscription.provider_updated_at
    ):
        return

    statuses = {
        "subscription_payment_failed": "past_due",
        "subscription_payment_refunded": "refunded",
        "subscription_payment_success": "active",
        "subscription_payment_recovered": "active",
    }
    new_status = statuses[event_name]
    if new_status == "active" and (
        subscription.plan not in PAID_PLANS
        or subscription.status not in {"active", "past_due", "unpaid"}
    ):
        new_status = subscription.status or "inactive"
    subscription.status = new_status
    subscription.provider_updated_at = provider_updated_at
    entitlement.status = new_status


def process_webhook(
    db: Session,
    payload: dict,
    raw_body: bytes,
    settings: Settings,
) -> str:
    meta = require_dict(payload.get("meta"), "meta")
    event_name = str(meta.get("event_name") or "")
    if not event_name:
        raise WebhookPayloadError("Webhook event_name is required")

    event_id = webhook_event_id(raw_body)
    existing = db.scalar(
        select(LemonSqueezyWebhookEvent).where(
            LemonSqueezyWebhookEvent.provider_event_id == event_id
        )
    )
    if existing is not None:
        return "duplicate"

    event = LemonSqueezyWebhookEvent(
        provider_event_id=event_id,
        event_name=event_name,
        raw_payload=raw_body.decode(),
    )
    db.add(event)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        return "duplicate"

    raw_payload = raw_body.decode()
    if event_name in {
        "subscription_created",
        "subscription_updated",
        "subscription_cancelled",
        "subscription_expired",
    }:
        upsert_subscription(db, payload, raw_payload, settings)
    elif event_name in {"order_created", "order_refunded"}:
        upsert_order(db, payload, raw_payload, settings, event_name)
    elif event_name in {
        "subscription_payment_failed",
        "subscription_payment_refunded",
        "subscription_payment_success",
        "subscription_payment_recovered",
    }:
        update_entitlement_for_invoice_event(db, payload, event_name)

    event.processed = True
    event.processed_at = datetime.now(UTC)
    db.commit()
    return "processed"
