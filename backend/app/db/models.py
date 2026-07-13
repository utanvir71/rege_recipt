from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_id() -> str:
    return str(uuid4())


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    is_admin: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("0"), nullable=False
    )


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    __table_args__ = (Index("idx_password_reset_user", "user_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    token_hash: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class Entitlement(Base):
    __tablename__ = "entitlements"
    __table_args__ = (Index("idx_entitlements_user", "user_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    plan: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    provider: Mapped[str | None] = mapped_column(String)
    provider_customer_id: Mapped[str | None] = mapped_column(String)
    provider_subscription_id: Mapped[str | None] = mapped_column(String, unique=True)
    current_period_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class Receipt(Base):
    __tablename__ = "receipts"
    __table_args__ = (
        Index("idx_receipts_user_created", "user_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    raw_input: Mapped[str | None] = mapped_column(Text)
    generated_json: Mapped[str] = mapped_column(Text, nullable=False)
    layout_type: Mapped[str] = mapped_column(String, nullable=False)
    format_name: Mapped[str] = mapped_column(String, nullable=False)
    generation_provider: Mapped[str] = mapped_column(String, nullable=False)
    provider_token_input: Mapped[int | None] = mapped_column(Integer)
    provider_token_output: Mapped[int | None] = mapped_column(Integer)
    provider_latency_ms: Mapped[int | None] = mapped_column(Integer)
    visibility: Mapped[str] = mapped_column(
        String, default="private", server_default="private", nullable=False
    )
    submitted_for_weekly: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("0"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class UsageEvent(Base):
    __tablename__ = "usage_events"
    __table_args__ = (Index("idx_usage_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    receipt_id: Mapped[str | None] = mapped_column(ForeignKey("receipts.id"))
    event_type: Mapped[str] = mapped_column(String, nullable=False)
    plan_at_time: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class WeeklyPublicReceipt(Base):
    __tablename__ = "weekly_public_receipts"
    __table_args__ = (Index("idx_weekly_public_user", "user_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    receipt_id: Mapped[str] = mapped_column(
        ForeignKey("receipts.id"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    anonymized_json: Mapped[str] = mapped_column(Text, nullable=False)
    user_consented: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("0"), nullable=False
    )
    admin_approved: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("0"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String, default="submitted", server_default="submitted", nullable=False
    )
    used_in_video_url: Mapped[str | None] = mapped_column(String)
    takedown_requested: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("0"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class LemonSqueezyOrder(Base):
    __tablename__ = "lemon_squeezy_orders"
    __table_args__ = (Index("idx_lemon_orders_user", "user_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    provider_order_id: Mapped[str | None] = mapped_column(String, unique=True)
    provider_customer_id: Mapped[str | None] = mapped_column(String)
    variant_id: Mapped[str | None] = mapped_column(String)
    plan: Mapped[str | None] = mapped_column(String)
    amount_cents: Mapped[int | None] = mapped_column(Integer)
    currency: Mapped[str | None] = mapped_column(String)
    status: Mapped[str | None] = mapped_column(String)
    provider_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    raw_payload: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class LemonSqueezySubscription(Base):
    __tablename__ = "lemon_squeezy_subscriptions"
    __table_args__ = (Index("idx_lemon_subscriptions_user", "user_id"),)

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"))
    provider_subscription_id: Mapped[str | None] = mapped_column(String, unique=True)
    provider_order_id: Mapped[str | None] = mapped_column(String)
    provider_customer_id: Mapped[str | None] = mapped_column(String)
    variant_id: Mapped[str | None] = mapped_column(String)
    plan: Mapped[str | None] = mapped_column(String)
    status: Mapped[str | None] = mapped_column(String)
    renews_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    provider_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    raw_payload: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class LemonSqueezyWebhookEvent(Base):
    __tablename__ = "lemon_squeezy_webhook_events"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=new_id)
    provider_event_id: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    event_name: Mapped[str] = mapped_column(String, nullable=False)
    processed: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("0"), nullable=False
    )
    raw_payload: Mapped[str] = mapped_column(Text, nullable=False)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
