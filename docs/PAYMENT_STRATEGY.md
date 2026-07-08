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
6. Backend stores event idempotently.
7. Backend updates subscription and entitlement.
8. User gets 10 receipts/day.

## Webhook requirements

- Verify webhook secret/signature.
- Store all webhook events in `lemon_squeezy_webhook_events`.
- Idempotency by provider event ID.
- Handle subscription created/updated/cancelled/payment failed/refunded.

## Important fee note

A true $1/month plan has poor margin because payment providers take fees. This app allows it because there is no free hosted AI generation, no unlimited usage, and the product is also a supportware experiment.

If costs become high, add a $4.99 Chaos Pro tier later.
