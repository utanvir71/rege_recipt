# API Spec

Base path: `/api`

## Auth

`POST /auth/register`
- email
- password
- password must be 8 to 128 characters
- returns a seven-day bearer access token

`POST /auth/login`
- email
- password, max 128 characters
- returns a seven-day bearer access token

Register/login response:
```json
{
  "access_token": "jwt",
  "token_type": "bearer",
  "expires_in_seconds": 604800
}
```

`GET /auth/me`
- requires `Authorization: Bearer <token>`
- returns the authenticated user profile

```json
{
  "id": "uuid",
  "email": "user@example.com",
  "is_admin": false,
  "created_at": "2026-07-14T00:00:00Z"
}
```

`POST /auth/password-reset/request`
- accepts `{ "email": "user@example.com" }`
- always returns the same message to prevent account enumeration
- sends SMTP email when configured; logs the reset link as a local fallback

`POST /auth/password-reset/confirm`
- accepts `{ "token": "...", "new_password": "8 to 128 characters" }`
- reset tokens expire after one hour, are single-use, and are stored only as hashes

## Receipts

`POST /receipts/generate`

Request:
```json
{
  "rant": "max 500 characters"
}
```

Response:
```json
{
  "id": "uuid",
  "generation_provider": "grok|template_fallback",
  "remaining_quota": 9,
  "card": {
    "layout_type": "ticket",
    "format_name": "Emotional Parking Citation",
    "title": "...",
    "sections": [
      { "label": "Violation", "value": "Replaying one conversation 47 times" }
    ],
    "footer": "Case dismissed after one deep breath."
  }
}
```

`GET /receipts`
- list user receipts

`DELETE /receipts/{id}`
- delete private receipt

`POST /receipts/{id}/submit-weekly`
- user opts into Weekly Best Receipt

## Public/weekly

`GET /public/weekly`
- public approved receipts

Admin-only later:
- `POST /admin/public-receipts/{id}/approve`
- `POST /admin/public-receipts/{id}/reject`

## Payments

`POST /payments/checkout`

- requires `Authorization: Bearer <token>`
- creates a Lemon Squeezy hosted checkout for the selected variant
- sends the authenticated local `user_id` as checkout custom data
- returns `503` when payment settings are incomplete
- returns `502` when Lemon Squeezy cannot create the checkout

Request:
```json
{
  "plan": "supporter_monthly_1_usd|supporter_yearly_10_usd"
}
```

Response:
```json
{
  "checkout_url": "https://..."
}
```

`POST /payments/lemonsqueezy/webhook`

- public provider callback; does not use bearer authentication
- verifies the `X-Signature` HMAC-SHA256 against the exact raw body
- verifies `X-Event-Name` matches `meta.event_name`
- stores each distinct raw body once using its SHA-256 digest as the idempotency key
- upserts supported orders, subscriptions, and entitlements
- ignores provider state events older than the stored provider `updated_at`
- deactivates entitlements when a subscription moves to an unsupported variant
- keeps a cancelled subscription entitled until its provider `ends_at` time
- marks failed payments and refunds inactive immediately
- restores an eligible subscription after payment success or recovery

Response:
```json
{
  "status": "processed|duplicate"
}
```

## Usage

`GET /usage/me`

- requires `Authorization: Bearer <token>`
- counts successful receipt-generation events from the current UTC day
- both supporter plans have a limit of 10 receipts per UTC day
- an unpaid user receives an inactive result with a zero limit

Paid response example:
```json
{
  "plan": "supporter_monthly_1_usd",
  "entitlement_status": "active",
  "limit": 10,
  "used": 3,
  "remaining": 7,
  "reset_at": "2026-07-15T00:00:00Z"
}
```
