# Payment Strategy — Lemon Squeezy

## Decision

Use Lemon Squeezy hosted checkout for the web/PWA hosted version.

No Stripe, Apple IAP, Google Play Billing, or in-app native payment for MVP.

## Plans

- `supporter_monthly_1_usd`: $1/month billed monthly
- `supporter_yearly_10_usd`: $10/year billed yearly

There is no free hosted generation plan. Users can create an account before
paying, but receipt generation requires an active paid entitlement.

## User message

> You can use RageReceipt for free by downloading it from GitHub and self-hosting it. The hosted app requires a paid supporter plan: $1/month or $10/year.

## Checkout flow

1. User clicks monthly or yearly support plan.
2. Backend creates or returns Lemon Squeezy checkout URL.
3. User pays on hosted Lemon Squeezy checkout.
4. Lemon Squeezy sends webhook to backend.
5. Backend verifies signature.
6. Backend stores the event idempotently using a SHA-256 digest of the exact raw body.
7. Backend updates subscription and entitlement.
8. User gets 10 receipts/day.

## Webhook requirements

- Verify webhook secret/signature.
- Store all webhook events in `lemon_squeezy_webhook_events`.
- Lemon Squeezy does not send a unique delivery ID header, so use the signed raw
  body SHA-256 digest as the deterministic event key.
- Reject a webhook when the `X-Event-Name` header differs from
  `meta.event_name`.
- Handle subscription created/updated/cancelled/expired, payment failed/refunded,
  payment success/recovery, and order created/refunded.
- Preserve access for a cancelled subscription until its `ends_at` timestamp.
- Persist provider `updated_at` timestamps and ignore delayed events that are
  older than the stored subscription/order state.
- Treat missing or unsupported variant IDs as inactive; never retain an old paid
  plan when the provider moves a subscription to an unknown variant.

## Important fee note

A true $1/month plan has poor margin because payment providers take fees. This app allows it because there is no free hosted AI generation, no unlimited usage, and the product is also a supportware experiment.

If costs become high, add a $4.99 Chaos Pro tier later.
