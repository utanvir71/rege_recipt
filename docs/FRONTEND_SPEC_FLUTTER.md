# Flutter Frontend Spec

Use Codex frontend skill for clean mobile-first UI.

## Screens

1. Landing
2. Register/login
3. Generate receipt
4. Receipt result/share card
5. Pricing/paywall
6. Account/usage
7. Weekly Best opt-in

## Design style

- funny
- simple
- high contrast
- social-share friendly
- receipt/card aesthetic
- no complicated dashboards

## Generate screen fields

- Rant input, max 500 chars
- Generate button
- Remaining quota display

## Share card

Create a clean receipt card with:
- layout-specific visual treatment
- format name
- title
- 3 to 7 labeled sections
- footer

Supported layout types:
- receipt
- review
- warning_label
- ticket
- invoice
- report
- prescription
- certificate
- notice
- scorecard

## Payment

Open Lemon Squeezy hosted checkout URL in browser.
No card entry inside Flutter.
Generation UI must send users without an active paid entitlement to the pricing
screen instead of offering a free or anonymous receipt.
