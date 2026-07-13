import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.routes_payments import get_lemon_squeezy_client
from app.core.config import Settings
from app.db.models import User
from app.main import app
from app.services.lemon_squeezy import LemonSqueezyClient


def register(client: TestClient) -> str:
    response = client.post(
        "/api/auth/register",
        json={"email": "buyer@example.com", "password": "password123"},
    )
    assert response.status_code == 201
    return response.json()["access_token"]


def test_checkout_requires_authentication(client: TestClient):
    response = client.post(
        "/api/payments/checkout",
        json={"plan": "supporter_monthly_1_usd"},
    )

    assert response.status_code == 401


def test_checkout_rejects_unknown_plan(client: TestClient):
    token = register(client)

    response = client.post(
        "/api/payments/checkout",
        json={"plan": "unlimited"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("plan", "variant_id"),
    [
        ("supporter_monthly_1_usd", "1001"),
        ("supporter_yearly_10_usd", "1002"),
    ],
)
def test_checkout_uses_json_api_variant_and_local_user_custom_data(
    test_settings: Settings,
    plan: str,
    variant_id: str,
):
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["headers"] = dict(request.headers)
        captured["body"] = json.loads(request.content)
        return httpx.Response(
            201,
            json={
                "data": {
                    "type": "checkouts",
                    "id": "checkout-1",
                    "attributes": {
                        "url": "https://store.example.test/checkout/checkout-1"
                    },
                }
            },
        )

    service = LemonSqueezyClient(
        test_settings,
        transport=httpx.MockTransport(handler),
    )
    user = User(id="local-user-1", email="buyer@example.com", password_hash="hash")

    checkout_url = service.create_checkout(user, plan)

    assert checkout_url == "https://store.example.test/checkout/checkout-1"
    assert captured["headers"]["authorization"] == "Bearer test-lemon-api-key"
    data = captured["body"]["data"]
    assert data["relationships"]["store"]["data"]["id"] == "store-1"
    assert data["relationships"]["variant"]["data"]["id"] == variant_id
    assert data["attributes"]["product_options"] == {
        "redirect_url": "https://app.example.test/payment/success",
        "enabled_variants": [int(variant_id)],
    }
    assert data["attributes"]["checkout_data"] == {
        "email": "buyer@example.com",
        "custom": {"user_id": "local-user-1"},
    }


def test_checkout_endpoint_returns_provider_url(
    client: TestClient,
    test_settings: Settings,
):
    token = register(client)

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            201,
            json={
                "data": {
                    "type": "checkouts",
                    "id": "checkout-1",
                    "attributes": {"url": "https://store.example.test/checkout/1"},
                }
            },
        )

    app.dependency_overrides[get_lemon_squeezy_client] = lambda: LemonSqueezyClient(
        test_settings,
        transport=httpx.MockTransport(handler),
    )
    response = client.post(
        "/api/payments/checkout",
        json={"plan": "supporter_yearly_10_usd"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "checkout_url": "https://store.example.test/checkout/1"
    }
