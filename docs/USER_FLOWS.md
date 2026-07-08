# User Flows

## Unpaid user flow

1. User signs up.
2. User lands on pricing before generation.
3. Pricing screen offers $1/month or $10/year.
4. User cannot generate until Lemon Squeezy activates a paid entitlement.

## Paid user generation

1. User signs up or logs in.
2. User pays through Lemon Squeezy.
3. Webhook activates entitlement.
4. User can generate up to 10 receipts/day.
5. Usage resets daily.

## Weekly Best Receipt

1. User sees generated receipt.
2. User clicks Submit to Weekly Best.
3. App explains public use and privacy.
4. User opts in.
5. Backend creates anonymized public submission.
6. Admin approves manually.
7. Creator can use approved receipt in videos.

## GitHub self-host flow

1. Developer clones GitHub repo.
2. Copies `.env.example` to `.env`.
3. Adds optional Grok and Lemon keys.
4. Runs locally or on their own server.
