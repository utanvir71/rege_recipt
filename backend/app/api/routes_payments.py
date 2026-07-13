import json

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import Settings, get_settings
from app.core.security import verify_lemon_squeezy_signature
from app.db.models import User
from app.db.session import get_db
from app.schemas.payment import CheckoutRequest, CheckoutResponse
from app.services.lemon_squeezy import (
    LemonSqueezyClient,
    PaymentConfigurationError,
    PaymentProviderError,
    WebhookPayloadError,
    process_webhook,
)

router = APIRouter(prefix="/payments", tags=["payments"])


def get_lemon_squeezy_client(
    settings: Settings = Depends(get_settings),
) -> LemonSqueezyClient:
    return LemonSqueezyClient(settings)


@router.post("/checkout", response_model=CheckoutResponse)
def create_checkout(
    payload: CheckoutRequest,
    user: User = Depends(get_current_user),
    lemon: LemonSqueezyClient = Depends(get_lemon_squeezy_client),
) -> CheckoutResponse:
    try:
        checkout_url = lemon.create_checkout(user, payload.plan)
    except PaymentConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payments are not configured",
        ) from exc
    except PaymentProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to create checkout",
        ) from exc
    return CheckoutResponse(checkout_url=checkout_url)


@router.post("/lemonsqueezy/webhook")
async def lemon_squeezy_webhook(
    request: Request,
    x_signature: str | None = Header(default=None, alias="X-Signature"),
    x_event_name: str | None = Header(default=None, alias="X-Event-Name"),
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    raw_body = await request.body()
    if not verify_lemon_squeezy_signature(raw_body, x_signature, settings):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature",
        )
    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid webhook payload",
        ) from exc

    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid webhook payload",
        )
    metadata = payload.get("meta")
    if not isinstance(metadata, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid webhook payload",
        )
    payload_event_name = metadata.get("event_name")
    if x_event_name != payload_event_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Webhook event name mismatch",
        )
    try:
        result = process_webhook(db, payload, raw_body, settings)
    except WebhookPayloadError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Invalid webhook payload",
        ) from exc
    return {"status": result}
