from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import Base
from app.db.models import PasswordResetToken
from app.db.session import create_database_engine, initialize_database


EXPECTED_TABLES = {
    "users",
    "password_reset_tokens",
    "entitlements",
    "receipts",
    "usage_events",
    "weekly_public_receipts",
    "lemon_squeezy_orders",
    "lemon_squeezy_subscriptions",
    "lemon_squeezy_webhook_events",
}


def test_sqlalchemy_models_create_the_paid_mvp_tables():
    engine = create_engine("sqlite:///:memory:")

    Base.metadata.create_all(engine)

    assert set(inspect(engine).get_table_names()) == EXPECTED_TABLES


def test_password_reset_and_provider_metadata_columns_exist():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    inspector = inspect(engine)

    reset_columns = {
        column["name"]
        for column in inspector.get_columns("password_reset_tokens")
    }
    receipt_columns = {
        column["name"] for column in inspector.get_columns("receipts")
    }

    assert {
        "id",
        "user_id",
        "token_hash",
        "expires_at",
        "used_at",
        "created_at",
    } <= reset_columns
    assert {
        "provider_token_input",
        "provider_token_output",
        "provider_latency_ms",
    } <= receipt_columns


def test_orm_schema_has_required_composite_indexes_and_server_defaults():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    inspector = inspect(engine)

    receipt_indexes = {
        index["name"]: tuple(index["column_names"])
        for index in inspector.get_indexes("receipts")
    }
    usage_indexes = {
        index["name"]: tuple(index["column_names"])
        for index in inspector.get_indexes("usage_events")
    }
    receipt_columns = {
        column["name"]: column for column in inspector.get_columns("receipts")
    }

    assert receipt_indexes["idx_receipts_user_created"] == (
        "user_id",
        "created_at",
    )
    assert usage_indexes["idx_usage_user_created"] == ("user_id", "created_at")
    assert receipt_columns["visibility"]["default"] == "'private'"
    assert receipt_columns["submitted_for_weekly"]["default"] == "0"


def test_sqlite_engine_enforces_foreign_keys():
    settings = Settings(_env_file=None, database_url="sqlite:///:memory:")
    engine = create_database_engine(settings)
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        db.add(
            PasswordResetToken(
                user_id="missing-user",
                token_hash="hash",
                expires_at=datetime.now(UTC) + timedelta(hours=1),
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()


def test_initialize_database_adds_provider_order_id_to_phase_one_database():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.exec_driver_sql(
            """
            CREATE TABLE lemon_squeezy_orders (
              id TEXT PRIMARY KEY,
              provider_order_id TEXT UNIQUE
            )
            """
        )
        connection.exec_driver_sql(
            """
            CREATE TABLE lemon_squeezy_subscriptions (
              id TEXT PRIMARY KEY,
              provider_subscription_id TEXT UNIQUE
            )
            """
        )
        connection.exec_driver_sql(
            """
            INSERT INTO lemon_squeezy_orders (
              id, provider_order_id
            ) VALUES ('legacy-order', 'order-1')
            """
        )
        connection.exec_driver_sql(
            """
            INSERT INTO lemon_squeezy_subscriptions (
              id, provider_subscription_id
            ) VALUES ('legacy-row', 'subscription-1')
            """
        )

    initialize_database(engine)

    subscription_columns = {
        column["name"]
        for column in inspect(engine).get_columns("lemon_squeezy_subscriptions")
    }
    order_columns = {
        column["name"]
        for column in inspect(engine).get_columns("lemon_squeezy_orders")
    }
    with engine.connect() as connection:
        stored_id = connection.exec_driver_sql(
            "SELECT id FROM lemon_squeezy_subscriptions"
        ).scalar_one()
    assert {"provider_order_id", "provider_updated_at"} <= subscription_columns
    assert "provider_updated_at" in order_columns
    assert stored_id == "legacy-row"


def test_orm_and_reference_sql_have_matching_schema_metadata():
    orm_engine = create_engine("sqlite:///:memory:")
    sql_engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(orm_engine)
    schema_path = Path(__file__).parents[2] / "sql" / "schema.sql"
    with sql_engine.begin() as connection:
        for statement in schema_path.read_text().split(";"):
            if statement.strip():
                connection.exec_driver_sql(statement)

    orm_inspector = inspect(orm_engine)
    sql_inspector = inspect(sql_engine)
    assert orm_inspector.get_table_names() == sql_inspector.get_table_names()

    for table_name in orm_inspector.get_table_names():
        orm_columns = {
            column["name"]: (
                bool(column["primary_key"]),
                column["nullable"] if not column["primary_key"] else False,
                column["default"],
            )
            for column in orm_inspector.get_columns(table_name)
        }
        sql_columns = {
            column["name"]: (
                bool(column["primary_key"]),
                column["nullable"] if not column["primary_key"] else False,
                column["default"],
            )
            for column in sql_inspector.get_columns(table_name)
        }
        orm_indexes = {
            (index["name"], tuple(index["column_names"]))
            for index in orm_inspector.get_indexes(table_name)
        }
        sql_indexes = {
            (index["name"], tuple(index["column_names"]))
            for index in sql_inspector.get_indexes(table_name)
        }
        orm_uniques = {
            tuple(constraint["column_names"])
            for constraint in orm_inspector.get_unique_constraints(table_name)
        }
        sql_uniques = {
            tuple(constraint["column_names"])
            for constraint in sql_inspector.get_unique_constraints(table_name)
        }

        assert orm_columns == sql_columns, table_name
        assert orm_indexes == sql_indexes, table_name
        assert orm_uniques == sql_uniques, table_name
