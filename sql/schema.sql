CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  email TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  is_admin INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS password_reset_tokens (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  token_hash TEXT UNIQUE NOT NULL,
  expires_at TEXT NOT NULL,
  used_at TEXT,
  created_at TEXT NOT NULL,
  FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS entitlements (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  plan TEXT NOT NULL,
  status TEXT NOT NULL,
  provider TEXT,
  provider_customer_id TEXT,
  provider_subscription_id TEXT UNIQUE,
  current_period_end TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS receipts (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  raw_input TEXT,
  generated_json TEXT NOT NULL,
  layout_type TEXT NOT NULL,
  format_name TEXT NOT NULL,
  generation_provider TEXT NOT NULL,
  provider_token_input INTEGER,
  provider_token_output INTEGER,
  provider_latency_ms INTEGER,
  visibility TEXT NOT NULL DEFAULT 'private',
  submitted_for_weekly INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  deleted_at TEXT,
  FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS usage_events (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  receipt_id TEXT,
  event_type TEXT NOT NULL,
  plan_at_time TEXT NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY(user_id) REFERENCES users(id),
  FOREIGN KEY(receipt_id) REFERENCES receipts(id)
);

CREATE TABLE IF NOT EXISTS weekly_public_receipts (
  id TEXT PRIMARY KEY,
  receipt_id TEXT NOT NULL,
  user_id TEXT NOT NULL,
  anonymized_json TEXT NOT NULL,
  user_consented INTEGER NOT NULL DEFAULT 0,
  admin_approved INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'submitted',
  used_in_video_url TEXT,
  takedown_requested INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  FOREIGN KEY(receipt_id) REFERENCES receipts(id),
  FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS lemon_squeezy_orders (
  id TEXT PRIMARY KEY,
  user_id TEXT,
  provider_order_id TEXT UNIQUE,
  provider_customer_id TEXT,
  variant_id TEXT,
  plan TEXT,
  amount_cents INTEGER,
  currency TEXT,
  status TEXT,
  provider_updated_at TEXT,
  raw_payload TEXT,
  created_at TEXT NOT NULL,
  FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS lemon_squeezy_subscriptions (
  id TEXT PRIMARY KEY,
  user_id TEXT,
  provider_subscription_id TEXT UNIQUE,
  provider_order_id TEXT,
  provider_customer_id TEXT,
  variant_id TEXT,
  plan TEXT,
  status TEXT,
  renews_at TEXT,
  ends_at TEXT,
  provider_updated_at TEXT,
  raw_payload TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  FOREIGN KEY(user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS lemon_squeezy_webhook_events (
  id TEXT PRIMARY KEY,
  provider_event_id TEXT UNIQUE NOT NULL,
  event_name TEXT NOT NULL,
  processed INTEGER NOT NULL DEFAULT 0,
  raw_payload TEXT NOT NULL,
  received_at TEXT NOT NULL,
  processed_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_usage_user_created ON usage_events(user_id, created_at);
CREATE INDEX IF NOT EXISTS idx_receipts_user_created ON receipts(user_id, created_at);
CREATE INDEX IF NOT EXISTS idx_password_reset_user ON password_reset_tokens(user_id);
CREATE INDEX IF NOT EXISTS idx_entitlements_user ON entitlements(user_id);
CREATE INDEX IF NOT EXISTS idx_weekly_public_user ON weekly_public_receipts(user_id);
CREATE INDEX IF NOT EXISTS idx_lemon_orders_user ON lemon_squeezy_orders(user_id);
CREATE INDEX IF NOT EXISTS idx_lemon_subscriptions_user ON lemon_squeezy_subscriptions(user_id);
