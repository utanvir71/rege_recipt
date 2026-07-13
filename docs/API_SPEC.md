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
- receives provider webhooks
- verifies signature
- updates entitlements

## Usage

`GET /usage/me`
- returns current plan, quota, used count, reset time
