import base64
import json
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from app.main import app


def register(
    client: TestClient,
    email: str = "user@example.com",
    password: str = "correct-horse",
):
    return client.post(
        "/api/auth/register", json={"email": email, "password": password}
    )


def decode_jwt_payload_without_verification(token: str) -> dict:
    encoded_payload = token.split(".")[1]
    encoded_payload += "=" * (-len(encoded_payload) % 4)
    return json.loads(base64.urlsafe_b64decode(encoded_payload))


def test_register_normalizes_email_and_returns_seven_day_bearer_token(
    client: TestClient,
):
    response = register(client, email="  User@Example.COM  ")

    assert response.status_code == 201
    assert response.json()["token_type"] == "bearer"
    assert response.json()["expires_in_seconds"] == 604800

    token = response.json()["access_token"]
    payload = decode_jwt_payload_without_verification(token)
    issued_at = datetime.fromtimestamp(payload["iat"], UTC)
    expires_at = datetime.fromtimestamp(payload["exp"], UTC)
    assert expires_at - issued_at == timedelta(days=7)

    me_response = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert me_response.status_code == 200
    assert me_response.json()["email"] == "user@example.com"


def test_register_rejects_duplicate_normalized_email(client: TestClient):
    assert register(client).status_code == 201

    response = register(client, email=" USER@EXAMPLE.COM ")

    assert response.status_code == 409


def test_register_rejects_password_shorter_than_eight_characters(
    client: TestClient,
):
    response = register(client, password="short")

    assert response.status_code == 422


def test_auth_rejects_passwords_over_128_characters(client: TestClient):
    oversized = "p" * 129

    register_response = register(client, password=oversized)
    login_response = client.post(
        "/api/auth/login",
        json={"email": "user@example.com", "password": oversized},
    )

    assert register_response.status_code == 422
    assert login_response.status_code == 422


def test_login_accepts_valid_password_and_rejects_bad_password(client: TestClient):
    assert register(client).status_code == 201

    success = client.post(
        "/api/auth/login",
        json={"email": " USER@example.COM ", "password": "correct-horse"},
    )
    failure = client.post(
        "/api/auth/login",
        json={"email": "user@example.com", "password": "wrong-password"},
    )

    assert success.status_code == 200
    assert success.json()["access_token"]
    assert failure.status_code == 401
    assert failure.json()["detail"] == "Invalid email or password"


def test_me_requires_a_valid_bearer_token(client: TestClient):
    missing = client.get("/api/auth/me")
    invalid = client.get(
        "/api/auth/me", headers={"Authorization": "Bearer not-a-token"}
    )

    assert missing.status_code == 401
    assert invalid.status_code == 401


def test_openapi_declares_http_bearer_authentication():
    security_schemes = app.openapi()["components"]["securitySchemes"]

    assert security_schemes == {
        "HTTPBearer": {"type": "http", "scheme": "bearer"}
    }
