# Database Schema

SQLite MVP. Keep schema portable.

Startup performs additive SQLite upgrades for Phase 2 provider-order and
provider-timestamp columns so existing Phase 1 databases remain usable.

## users

- id TEXT PRIMARY KEY
- email TEXT UNIQUE NOT NULL
- password_hash TEXT NOT NULL
- created_at DATETIME
- is_admin BOOLEAN DEFAULT 0

## password_reset_tokens

- id TEXT PRIMARY KEY
- user_id TEXT NOT NULL
- token_hash TEXT UNIQUE NOT NULL
- expires_at DATETIME NOT NULL
- used_at DATETIME
- created_at DATETIME NOT NULL

## entitlements

- id TEXT PRIMARY KEY
- user_id TEXT NOT NULL
- plan TEXT NOT NULL
- status TEXT NOT NULL
- provider TEXT
- provider_customer_id TEXT
- provider_subscription_id TEXT UNIQUE
- current_period_end DATETIME
- created_at DATETIME
- updated_at DATETIME

## receipts

- id TEXT PRIMARY KEY
- user_id TEXT NOT NULL
- raw_input TEXT
- generated_json TEXT NOT NULL
- layout_type TEXT NOT NULL
- format_name TEXT NOT NULL
- generation_provider TEXT NOT NULL
- provider_token_input INTEGER
- provider_token_output INTEGER
- provider_latency_ms INTEGER
- visibility TEXT NOT NULL DEFAULT 'private'
- submitted_for_weekly BOOLEAN DEFAULT 0
- created_at DATETIME
- deleted_at DATETIME

## usage_events

- id TEXT PRIMARY KEY
- user_id TEXT NOT NULL
- receipt_id TEXT
- event_type TEXT NOT NULL
- plan_at_time TEXT NOT NULL
- created_at DATETIME

## weekly_public_receipts

- id TEXT PRIMARY KEY
- receipt_id TEXT NOT NULL
- user_id TEXT NOT NULL
- anonymized_json TEXT NOT NULL
- user_consented BOOLEAN NOT NULL DEFAULT 0
- admin_approved BOOLEAN NOT NULL DEFAULT 0
- status TEXT NOT NULL DEFAULT 'submitted'
- used_in_video_url TEXT
- takedown_requested BOOLEAN DEFAULT 0
- created_at DATETIME
- updated_at DATETIME

## lemon_squeezy_orders

- id TEXT PRIMARY KEY
- user_id TEXT
- provider_order_id TEXT UNIQUE
- provider_customer_id TEXT
- variant_id TEXT
- plan TEXT
- amount_cents INTEGER
- currency TEXT
- status TEXT
- provider_updated_at DATETIME
- raw_payload TEXT
- created_at DATETIME

## lemon_squeezy_subscriptions

- id TEXT PRIMARY KEY
- user_id TEXT
- provider_subscription_id TEXT UNIQUE
- provider_order_id TEXT
- provider_customer_id TEXT
- variant_id TEXT
- plan TEXT
- status TEXT
- renews_at DATETIME
- ends_at DATETIME
- provider_updated_at DATETIME
- raw_payload TEXT
- created_at DATETIME
- updated_at DATETIME

## lemon_squeezy_webhook_events

- id TEXT PRIMARY KEY
- provider_event_id TEXT UNIQUE NOT NULL (SHA-256 digest of the signed raw body)
- event_name TEXT NOT NULL
- processed BOOLEAN DEFAULT 0
- raw_payload TEXT NOT NULL
- received_at DATETIME
- processed_at DATETIME
