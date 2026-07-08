# API Spec

Base path: `/api`

## Auth

`POST /auth/register`
- email
- password

`POST /auth/login`
- email
- password

`GET /auth/me`
- returns user profile and entitlement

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
