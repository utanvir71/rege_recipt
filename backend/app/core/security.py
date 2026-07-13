import hashlib
import hmac
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from app.core.config import Settings


ALGORITHM = "HS256"
password_hasher = PasswordHash.recommended()


def normalize_email(email: str) -> str:
    return email.strip().lower()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_hasher.verify(password, password_hash)


def create_access_token(
    user_id: str,
    settings: Settings,
    now: datetime | None = None,
) -> str:
    if settings.jwt_secret_key is None:
        raise RuntimeError("JWT_SECRET_KEY must be configured")

    secret = settings.jwt_secret_key.get_secret_value()
    issued_at = now or datetime.now(UTC)
    expires_at = issued_at + timedelta(days=settings.access_token_expire_days)
    return jwt.encode(
        {"sub": user_id, "iat": issued_at, "exp": expires_at},
        secret,
        algorithm=ALGORITHM,
    )


def decode_access_token(token: str, settings: Settings) -> str:
    if settings.jwt_secret_key is None:
        raise jwt.InvalidTokenError("JWT secret is not configured")

    secret = settings.jwt_secret_key.get_secret_value()
    payload = jwt.decode(
        token,
        secret,
        algorithms=[ALGORITHM],
        options={"require": ["sub", "iat", "exp"]},
    )
    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        raise jwt.InvalidTokenError("Token subject is invalid")
    return subject


def hash_reset_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def verify_lemon_squeezy_signature(
    raw_body: bytes,
    signature: str | None,
    settings: Settings,
) -> bool:
    if signature is None or settings.lemon_squeezy_webhook_secret is None:
        return False
    expected = hmac.new(
        settings.lemon_squeezy_webhook_secret.get_secret_value().encode(),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)
