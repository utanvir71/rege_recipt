from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.db.models import Base
from app.db.session import get_db
from app.main import app


@pytest.fixture
def session_factory() -> sessionmaker[Session]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    yield factory
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        _env_file=None,
        database_url="sqlite://",
        jwt_secret_key="test-jwt-secret-that-is-long-enough",
        frontend_base_url="https://app.example.test",
        lemon_squeezy_store_id="store-1",
        lemon_squeezy_api_key="test-lemon-api-key",
        lemon_squeezy_webhook_secret="test-webhook-secret",
        lemon_squeezy_monthly_variant_id="1001",
        lemon_squeezy_yearly_variant_id="1002",
        lemon_squeezy_success_url="https://app.example.test/payment/success",
        lemon_squeezy_cancel_url="https://app.example.test/payment/cancel",
    )


@pytest.fixture
def client(
    session_factory: sessionmaker[Session], test_settings: Settings
) -> Iterator[TestClient]:
    def override_get_db() -> Iterator[Session]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = lambda: test_settings
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
