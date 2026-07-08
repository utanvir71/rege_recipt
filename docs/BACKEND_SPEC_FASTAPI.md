# FastAPI Backend Spec

## Main modules

- `main.py`: app boot
- `core/config.py`: env config
- `db/session.py`: DB setup
- `db/models.py`: models
- `api/routes_auth.py`: auth
- `api/routes_receipts.py`: receipt generation/list/delete
- `api/routes_payments.py`: Lemon Squeezy checkout/webhook
- `services/grok_client.py`: xAI client
- `services/receipt_generator.py`: orchestration
- `services/template_fallback.py`: fallback generator
- `services/usage_limiter.py`: plan limits
- `services/entitlements.py`: paid status
- `services/safety.py`: PII/safety scanner

## Important behavior

`POST /receipts/generate` must:
1. authenticate user
2. check usage quota
3. validate input length
4. run safety check
5. generate with Grok or fallback
6. save receipt
7. save usage event
8. return receipt + remaining quota

`POST /payments/lemonsqueezy/webhook` must:
1. verify signature
2. store event idempotently
3. update subscriptions/entitlements
4. never double-process same event
