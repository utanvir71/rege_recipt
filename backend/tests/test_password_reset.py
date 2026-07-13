import hashlib
import logging
import smtplib
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.api.routes_auth import consume_password_reset_tokens
from app.core.config import Settings
from app.db.models import Base, PasswordResetToken, User


def register(client: TestClient):
    response = client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "old-password"},
    )
    assert response.status_code == 201


def request_reset(client: TestClient, email: str = "user@example.com"):
    return client.post("/api/auth/password-reset/request", json={"email": email})


def reset_token_from_logs(caplog) -> str:
    marker = "token="
    matching = [record.message for record in caplog.records if marker in record.message]
    assert matching
    return matching[-1].split(marker, 1)[1].split()[0]


def test_reset_request_does_not_reveal_whether_account_exists(
    client: TestClient, caplog
):
    register(client)
    caplog.set_level(logging.WARNING)

    existing = request_reset(client)
    missing = request_reset(client, "missing@example.com")

    assert existing.status_code == 200
    assert missing.status_code == 200
    assert existing.json() == missing.json()


def test_reset_request_logs_fallback_and_stores_only_one_hour_token_hash(
    client: TestClient,
    session_factory: sessionmaker[Session],
    caplog,
):
    register(client)
    caplog.set_level(logging.WARNING)
    before = datetime.now(UTC)

    response = request_reset(client)

    assert response.status_code == 200
    raw_token = reset_token_from_logs(caplog)
    with session_factory() as db:
        stored = db.scalar(select(PasswordResetToken))
        assert stored is not None
        assert stored.token_hash == hashlib.sha256(raw_token.encode()).hexdigest()
        assert raw_token not in stored.token_hash
        expires_at = stored.expires_at.replace(tzinfo=UTC)
        created_at = stored.created_at.replace(tzinfo=UTC)
        assert expires_at - created_at == timedelta(hours=1)
        assert before <= created_at <= datetime.now(UTC)


def test_reset_confirm_rejects_invalid_and_expired_tokens(
    client: TestClient,
    session_factory: sessionmaker[Session],
    caplog,
):
    register(client)
    caplog.set_level(logging.WARNING)
    request_reset(client)
    raw_token = reset_token_from_logs(caplog)

    invalid = client.post(
        "/api/auth/password-reset/confirm",
        json={"token": "invalid-token", "new_password": "new-password"},
    )
    with session_factory() as db:
        stored = db.scalar(select(PasswordResetToken))
        assert stored is not None
        stored.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        db.commit()
    expired = client.post(
        "/api/auth/password-reset/confirm",
        json={"token": raw_token, "new_password": "new-password"},
    )

    assert invalid.status_code == 400
    assert expired.status_code == 400


def test_reset_confirm_updates_password_and_token_is_single_use(
    client: TestClient, caplog
):
    register(client)
    caplog.set_level(logging.WARNING)
    request_reset(client)
    raw_token = reset_token_from_logs(caplog)
    body = {"token": raw_token, "new_password": "new-password"}

    success = client.post("/api/auth/password-reset/confirm", json=body)
    reused = client.post("/api/auth/password-reset/confirm", json=body)
    old_login = client.post(
        "/api/auth/login",
        json={"email": "user@example.com", "password": "old-password"},
    )
    new_login = client.post(
        "/api/auth/login",
        json={"email": "user@example.com", "password": "new-password"},
    )

    assert success.status_code == 200
    assert reused.status_code == 400
    assert old_login.status_code == 401
    assert new_login.status_code == 200


def test_successful_reset_invalidates_other_tokens_for_the_user(
    client: TestClient, caplog
):
    register(client)
    caplog.set_level(logging.WARNING)
    request_reset(client)
    first_token = reset_token_from_logs(caplog)
    request_reset(client)
    second_token = reset_token_from_logs(caplog)

    first = client.post(
        "/api/auth/password-reset/confirm",
        json={"token": first_token, "new_password": "new-password"},
    )
    second = client.post(
        "/api/auth/password-reset/confirm",
        json={"token": second_token, "new_password": "other-password"},
    )

    assert first.status_code == 200
    assert second.status_code == 400


def test_reset_token_claim_is_atomic_across_database_sessions(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'atomic-reset.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    now = datetime.now(UTC)
    with factory() as db:
        user = User(email="user@example.com", password_hash="hash")
        db.add(user)
        db.flush()
        reset_token = PasswordResetToken(
            user_id=user.id,
            token_hash="token-hash",
            expires_at=now + timedelta(hours=1),
        )
        db.add(reset_token)
        db.commit()
        token_id = reset_token.id
        user_id = user.id

    def attempt_claim() -> bool:
        with factory() as db:
            claimed = consume_password_reset_tokens(db, token_id, user_id, now)
            if claimed:
                db.commit()
            else:
                db.rollback()
            return claimed

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: attempt_claim(), range(2)))

    assert sorted(results) == [False, True]


def test_reset_confirm_rejects_passwords_over_128_characters(
    client: TestClient, caplog
):
    register(client)
    caplog.set_level(logging.WARNING)
    request_reset(client)
    raw_token = reset_token_from_logs(caplog)

    response = client.post(
        "/api/auth/password-reset/confirm",
        json={"token": raw_token, "new_password": "p" * 129},
    )

    assert response.status_code == 422


class FakeSmtp:
    instances: list["FakeSmtp"] = []

    def __init__(self, host: str, port: int, timeout: int):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.started_tls = False
        self.login_credentials: tuple[str, str] | None = None
        self.message = None
        self.__class__.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def starttls(self):
        self.started_tls = True

    def login(self, username: str, password: str):
        self.login_credentials = (username, password)

    def send_message(self, message):
        self.message = message


class FailingSmtp(FakeSmtp):
    def send_message(self, message):
        raise smtplib.SMTPException("mail server unavailable")


def test_configured_smtp_sends_reset_link(
    client: TestClient,
    test_settings: Settings,
    caplog,
    monkeypatch,
):
    register(client)
    FakeSmtp.instances.clear()
    test_settings.smtp_host = "smtp.example.test"
    test_settings.smtp_username = "smtp-user"
    test_settings.smtp_password = "smtp-password"
    test_settings.smtp_from_email = "noreply@example.test"
    monkeypatch.setattr("smtplib.SMTP", FakeSmtp)
    caplog.set_level(logging.WARNING)

    response = request_reset(client)

    assert response.status_code == 200
    smtp = FakeSmtp.instances[-1]
    assert smtp.started_tls is True
    assert smtp.login_credentials == ("smtp-user", "smtp-password")
    assert "https://app.example.test/reset-password?token=" in smtp.message.get_content()
    assert not [record for record in caplog.records if "token=" in record.message]


def test_smtp_failure_does_not_change_reset_request_response(
    client: TestClient,
    test_settings: Settings,
    monkeypatch,
):
    register(client)
    test_settings.smtp_host = "smtp.example.test"
    test_settings.smtp_from_email = "noreply@example.test"
    monkeypatch.setattr("smtplib.SMTP", FailingSmtp)

    existing = request_reset(client)
    missing = request_reset(client, "missing@example.com")

    assert existing.status_code == 200
    assert existing.json() == missing.json()
