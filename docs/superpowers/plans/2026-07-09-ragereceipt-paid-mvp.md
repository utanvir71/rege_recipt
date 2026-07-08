# RageReceipt Paid MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the paid-only hosted RageReceipt MVP with email/password auth, Lemon Squeezy entitlement, 10/day paid usage limit, rant-only AI/template generation, flexible card layouts, soft delete, and Weekly Best opt-in.

**Architecture:** FastAPI owns auth, payment state, usage limits, safety checks, Grok calls, template fallback, and all persistence in SQLite. Flutter is a thin client: auth forms, pricing checkout, rant input, generated-card rendering, account/usage, receipt history, and Weekly Best opt-in. Grok is backend-only; hosted generation is blocked unless the user has an active paid entitlement.

**Tech Stack:** Python FastAPI, SQLAlchemy, SQLite, pytest, JWT bearer auth, SMTP password reset, Lemon Squeezy hosted checkout/webhooks, Grok/xAI backend API, Flutter web/PWA.

---

## Settled Decisions

- Hosted app has no free generation and no anonymous generation.
- MIT GitHub/self-hosting remains allowed; hosted product rules are paid-only.
- Email/password auth, no email verification.
- Passwords require minimum 8 characters.
- Auth returns JWT access token only, expiring after 7 days.
- Password reset uses SMTP when configured, log fallback when not configured, token expires after 1 hour.
- Signup succeeds, then frontend shows pricing screen before Lemon Squeezy checkout.
- Lemon Squeezy has monthly `$1` and yearly `$10` variants; both plans have identical app features and 10 receipts/day.
- Cancelled subscriptions remain active until `current_period_end`.
- Receipt deletion is soft delete with `deleted_at`.
- Weekly Best is in MVP, with explicit opt-in, anonymized card JSON, admin approval, takedown flag, and no raw rant publication.
- Generation request is only `{ "rant": "..." }`, max 500 chars. Reject over 500 chars with `422`; do not silently truncate user input.
- AI may invent `format_name`, but `layout_type` must be one of `receipt`, `review`, `warning_label`, `ticket`, `invoice`, `report`, `prescription`, `certificate`, `notice`, `scorecard`.
- Generated card schema is:

```json
{
  "layout_type": "ticket",
  "format_name": "Emotional Parking Citation",
  "title": "Citation for Overthinking in a No-Peace Zone",
  "sections": [
    { "label": "Violation", "value": "Replaying one conversation 47 times" },
    { "label": "Fine", "value": "One glass of water and no texting" },
    { "label": "Status", "value": "Emotionally parked but recoverable" }
  ],
  "footer": "Case dismissed after one deep breath."
}
```

## Task 1: Align Backend Schema And API Contract

**Files:**
- Modify: `sql/schema.sql`
- Modify: `docs/DATABASE_SCHEMA.md`
- Modify: `docs/API_SPEC.md`
- Modify: `backend/app/db/models.py`
- Create: `backend/app/schemas/auth.py`
- Create: `backend/app/schemas/receipt.py`
- Create: `backend/app/schemas/payment.py`
- Create: `backend/app/schemas/usage.py`
- Test: `backend/tests/test_models_schema.py`
- Test: `backend/tests/test_receipt_schema.py`

- [ ] **Step 1: Write failing schema tests**

Create tests that verify SQLAlchemy creates these tables: `users`, `password_reset_tokens`, `entitlements`, `receipts`, `usage_events`, `weekly_public_receipts`, `lemon_squeezy_orders`, `lemon_squeezy_subscriptions`, `lemon_squeezy_webhook_events`.

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_models_schema.py -q
```

Expected: fail because models are not implemented.

- [ ] **Step 2: Write failing receipt schema tests**

Test `ReceiptCard` accepts valid schema, rejects unknown `layout_type`, rejects fewer than 3 sections, rejects more than 7 sections, and trims overlong generated strings.

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_receipt_schema.py -q
```

Expected: fail because schemas are not implemented.

- [ ] **Step 3: Implement SQLAlchemy models**

Use SQLAlchemy models matching `sql/schema.sql`. Add fields missing from current docs:

- `password_reset_tokens`: `id`, `user_id`, `token_hash`, `expires_at`, `used_at`, `created_at`
- `receipts`: `provider_token_input`, `provider_token_output`, `provider_latency_ms`, nullable
- `receipts`: `layout_type`, `format_name`, `generated_json`, `raw_input`, `deleted_at`

- [ ] **Step 4: Implement Pydantic schemas**

Create schema modules for auth, receipts, payments, usage. Use exact response shapes:

```json
{
  "access_token": "jwt",
  "token_type": "bearer",
  "expires_in_seconds": 604800
}
```

```json
{
  "id": "uuid",
  "generation_provider": "grok",
  "remaining_quota": 9,
  "card": {
    "layout_type": "ticket",
    "format_name": "Emotional Parking Citation",
    "title": "Citation",
    "sections": [
      { "label": "Violation", "value": "Overthinking" },
      { "label": "Fine", "value": "One water" },
      { "label": "Action", "value": "Do not text" }
    ],
    "footer": "Case dismissed."
  }
}
```

- [ ] **Step 5: Run tests**

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_models_schema.py backend/tests/test_receipt_schema.py -q
```

Expected: pass.

## Task 2: Backend Auth And Password Reset

**Files:**
- Modify: `backend/requirements.txt`
- Modify: `backend/app/core/config.py`
- Modify: `backend/app/core/security.py`
- Create: `backend/app/api/deps.py`
- Modify: `backend/app/api/routes_auth.py`
- Create: `backend/app/services/email.py`
- Test: `backend/tests/test_auth.py`
- Test: `backend/tests/test_password_reset.py`

- [ ] **Step 1: Add auth dependencies**

Add password hashing, JWT, and email validation dependencies. Prefer boring stable packages: `PyJWT`, `pwdlib[argon2]` or `passlib[bcrypt]`, and `email-validator`.

- [ ] **Step 2: Write failing auth tests**

Cover register success, normalized lowercase email, duplicate email rejection, password shorter than 8 rejection, login success, bad password rejection, `/auth/me` requiring `Authorization: Bearer <token>`, and token expiry set to 7 days.

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_auth.py -q
```

Expected: fail.

- [ ] **Step 3: Implement auth**

Implement:

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me`

Normalize email by trimming whitespace and lowercasing the whole address. Do not implement email verification or email change.

- [ ] **Step 4: Write failing password reset tests**

Cover reset request for existing email, no account enumeration in response, SMTP-missing log fallback, token expiry after 1 hour, invalid token rejection, used token rejection, and successful password update.

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_password_reset.py -q
```

Expected: fail.

- [ ] **Step 5: Implement password reset**

Implement:

- `POST /api/auth/password-reset/request`
- `POST /api/auth/password-reset/confirm`

Use `FRONTEND_BASE_URL` to build `https://.../reset-password?token=...`. Store only token hashes in SQLite.

- [ ] **Step 6: Run auth tests**

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_auth.py backend/tests/test_password_reset.py -q
```

Expected: pass.

## Task 3: Entitlements, Usage Limits, And Usage API

**Files:**
- Modify: `backend/app/services/entitlements.py`
- Modify: `backend/app/services/usage_limiter.py`
- Create: `backend/app/api/routes_usage.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/test_entitlements.py`
- Test: `backend/tests/test_usage_limiter.py`

- [ ] **Step 1: Write failing entitlement tests**

Cover active monthly/yearly entitlement, cancelled entitlement active until `current_period_end`, cancelled entitlement inactive after `current_period_end`, unpaid user inactive, and anonymous request rejected.

- [ ] **Step 2: Write failing usage tests**

Cover paid user remaining quota starts at 10, 10 successful usage events exhaust quota, 11th is blocked, daily reset uses UTC day, and failed entitlement does not count usage.

- [ ] **Step 3: Implement services**

Implement `get_active_entitlement(user, now)` and `get_usage_status(user, now)`. Plan keys are `supporter_monthly_1_usd` and `supporter_yearly_10_usd`.

- [ ] **Step 4: Implement `GET /api/usage/me`**

Return:

```json
{
  "plan": "supporter_monthly_1_usd",
  "entitlement_status": "active",
  "limit": 10,
  "used": 2,
  "remaining": 8,
  "reset_at": "2026-07-10T00:00:00Z"
}
```

- [ ] **Step 5: Run tests**

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_entitlements.py backend/tests/test_usage_limiter.py -q
```

Expected: pass.

## Task 4: Lemon Squeezy Checkout And Webhooks

**Files:**
- Modify: `backend/app/core/config.py`
- Modify: `backend/app/core/security.py`
- Modify: `backend/app/services/lemon_squeezy.py`
- Modify: `backend/app/api/routes_payments.py`
- Test: `backend/tests/test_payments_checkout.py`
- Test: `backend/tests/test_payments_webhook.py`

- [ ] **Step 1: Write failing checkout tests**

Cover auth required, monthly/yearly plan accepted, unknown plan rejected, checkout request includes local `user_id` in Lemon Squeezy custom data, and response shape is `{ "checkout_url": "https://..." }`.

- [ ] **Step 2: Write failing webhook tests**

Cover invalid signature rejection, duplicate `provider_event_id` idempotency, subscription created/updated/cancelled/payment_failed/refunded handling, and entitlement update with `current_period_end`.

- [ ] **Step 3: Implement checkout**

Use env variables:

- `LEMON_SQUEEZY_STORE_ID`
- `LEMON_SQUEEZY_API_KEY`
- `LEMON_SQUEEZY_WEBHOOK_SECRET`
- `LEMON_SQUEEZY_MONTHLY_VARIANT_ID`
- `LEMON_SQUEEZY_YEARLY_VARIANT_ID`
- `LEMON_SQUEEZY_SUCCESS_URL`
- `LEMON_SQUEEZY_CANCEL_URL`

Pass local `user_id` in provider custom data so webhooks can attach subscriptions reliably.

- [ ] **Step 4: Implement webhook processing**

Verify HMAC signature, store raw payload, mark events processed once, and never double-process the same provider event.

- [ ] **Step 5: Run tests**

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_payments_checkout.py backend/tests/test_payments_webhook.py -q
```

Expected: pass.

## Task 5: Safety Scanner And Template Fallback

**Files:**
- Modify: `backend/app/services/safety.py`
- Modify: `backend/app/services/template_fallback.py`
- Modify: `templates/receipt_templates.json`
- Modify: `templates/phrase_pools.json`
- Test: `backend/tests/test_safety.py`
- Test: `backend/tests/test_template_fallback.py`

- [ ] **Step 1: Write failing safety tests**

Reject generation-danger content: threats, self-harm intent, protected-class hate, sexual content involving minors, doxxing, revenge instructions. Detect PII for public submission: emails, phone numbers, address-like strings, and likely full names.

- [ ] **Step 2: Implement safety service**

For MVP, reject dangerous generation input. For public submission, reject or anonymize PII before writing public rows.

- [ ] **Step 3: Write failing fallback tests**

Fallback must return valid `ReceiptCard`, use approved `layout_type`, include 3-7 sections, trim fields, and be deterministic enough for tests.

- [ ] **Step 4: Implement fallback**

Use template JSON files and rant-derived safe generic phrases. Mark provider as `template_fallback`.

- [ ] **Step 5: Run tests**

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_safety.py backend/tests/test_template_fallback.py -q
```

Expected: pass.

## Task 6: Grok Client And Receipt Generation Orchestration

**Files:**
- Modify: `backend/app/services/grok_client.py`
- Modify: `backend/app/services/receipt_generator.py`
- Modify: `backend/app/api/routes_receipts.py`
- Test: `backend/tests/test_grok_client.py`
- Test: `backend/tests/test_receipts_generate.py`

- [ ] **Step 1: Write failing Grok tests**

Cover backend-only API key config, timeout, one retry only, strict JSON parsing, invalid JSON fallback signal, invalid `layout_type` fallback signal, and no raw provider error exposed to API response.

- [ ] **Step 2: Implement Grok client**

Build prompt from `docs/PROMPTS.md`. Return parsed provider result plus token/latency metadata when available.

- [ ] **Step 3: Write failing generate endpoint tests**

Cover anonymous blocked, unpaid authenticated blocked before Grok/template work, over-500 rant rejected with `422`, dangerous content rejected before entitlement count, paid user success, usage event inserted only after successful generation, receipt inserted with `raw_input`, `generated_json`, `layout_type`, `format_name`, provider metadata, and remaining quota.

- [ ] **Step 4: Implement orchestration**

Generation order:

1. authenticated user
2. validate rant length
3. safety check
4. active entitlement
5. daily quota
6. Grok attempt
7. fallback if Grok fails validation or request
8. save receipt
9. save usage event
10. return card and remaining quota

- [ ] **Step 5: Run tests**

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_grok_client.py backend/tests/test_receipts_generate.py -q
```

Expected: pass.

## Task 7: Receipt History, Soft Delete, Weekly Best, And Public Gallery

**Files:**
- Modify: `backend/app/api/routes_receipts.py`
- Modify: `backend/app/api/routes_public.py`
- Test: `backend/tests/test_receipts_history_delete.py`
- Test: `backend/tests/test_weekly_best.py`

- [ ] **Step 1: Write failing history/delete tests**

Cover `GET /api/receipts` returns only current user receipts, excludes soft-deleted receipts, and `DELETE /api/receipts/{id}` sets `deleted_at` without deleting the row.

- [ ] **Step 2: Implement history/delete**

Keep receipts private by default. Never allow users to delete another user's receipt.

- [ ] **Step 3: Write failing Weekly Best tests**

Cover explicit opt-in required, raw rant never copied to public table, PII scanner runs before submission, anonymized card JSON stored, default status is `submitted`, public gallery returns only `admin_approved` and non-takedown rows.

- [ ] **Step 4: Implement Weekly Best**

Implement:

- `POST /api/receipts/{id}/submit-weekly`
- `GET /api/public/weekly`

Keep admin approval endpoints minimal or later-only unless needed for manual testing.

- [ ] **Step 5: Run tests**

Run:

```bash
backend/.venv/bin/python -m pytest backend/tests/test_receipts_history_delete.py backend/tests/test_weekly_best.py -q
```

Expected: pass.

## Task 8: Flutter API Client, Models, And Session State

**Files:**
- Modify: `frontend/pubspec.yaml`
- Modify: `frontend/lib/services/api_client.dart`
- Create: `frontend/lib/models/auth.dart`
- Create: `frontend/lib/models/usage.dart`
- Create: `frontend/lib/models/receipt_card.dart`
- Create: `frontend/lib/models/receipt.dart`
- Create: `frontend/lib/models/public_receipt.dart`
- Create: `frontend/lib/state/session_controller.dart`
- Test: `frontend/test/api_client_test.dart`
- Test: `frontend/test/session_controller_test.dart`

- [ ] **Step 1: Write failing Dart tests**

Test JSON parsing for auth token, usage status, receipt card, receipt history, public receipt. Test API client sends bearer token and generation body is exactly `{ "rant": "..." }`.

- [ ] **Step 2: Implement models/client**

Add `url_launcher` for checkout. Use simple in-memory token state first; add persistence only after core flow works.

- [ ] **Step 3: Run tests**

Run:

```bash
cd frontend && flutter test test/api_client_test.dart test/session_controller_test.dart
```

Expected: pass when Flutter is installed.

## Task 9: Flutter Auth, Pricing, Generate, And Account Flow

**Files:**
- Modify: `frontend/lib/app.dart`
- Create: `frontend/lib/screens/auth_screen.dart`
- Create: `frontend/lib/screens/pricing_screen.dart`
- Create: `frontend/lib/screens/generate_screen.dart`
- Create: `frontend/lib/screens/account_screen.dart`
- Create: `frontend/lib/widgets/plan_card.dart`
- Create: `frontend/lib/widgets/quota_badge.dart`
- Test: `frontend/test/auth_flow_test.dart`
- Test: `frontend/test/pricing_flow_test.dart`
- Test: `frontend/test/generate_flow_test.dart`

- [ ] **Step 1: Write failing widget tests**

Cover register/login validation, signup routing to pricing, monthly/yearly plan buttons call checkout, generate screen blocks unpaid users, paid user can submit rant, and input caps at 500 chars.

- [ ] **Step 2: Implement screens**

Primary flow:

1. unauthenticated user sees auth screen
2. signup/login succeeds
3. if entitlement inactive, show pricing
4. after checkout return, user can refresh entitlement
5. active user sees generate screen and quota

- [ ] **Step 3: Run tests**

Run:

```bash
cd frontend && flutter test test/auth_flow_test.dart test/pricing_flow_test.dart test/generate_flow_test.dart
```

Expected: pass when Flutter is installed.

## Task 10: Flutter Generated Card Layouts, History, And Weekly Best

**Files:**
- Create: `frontend/lib/widgets/generated_card.dart`
- Create: `frontend/lib/widgets/card_layouts/receipt_layout.dart`
- Create: `frontend/lib/widgets/card_layouts/review_layout.dart`
- Create: `frontend/lib/widgets/card_layouts/warning_label_layout.dart`
- Create: `frontend/lib/widgets/card_layouts/ticket_layout.dart`
- Create: `frontend/lib/widgets/card_layouts/invoice_layout.dart`
- Create: `frontend/lib/widgets/card_layouts/report_layout.dart`
- Create: `frontend/lib/widgets/card_layouts/prescription_layout.dart`
- Create: `frontend/lib/widgets/card_layouts/certificate_layout.dart`
- Create: `frontend/lib/widgets/card_layouts/notice_layout.dart`
- Create: `frontend/lib/widgets/card_layouts/scorecard_layout.dart`
- Create: `frontend/lib/screens/receipt_result_screen.dart`
- Create: `frontend/lib/screens/receipt_history_screen.dart`
- Create: `frontend/lib/screens/weekly_best_screen.dart`
- Test: `frontend/test/generated_card_test.dart`
- Test: `frontend/test/weekly_best_flow_test.dart`

- [ ] **Step 1: Write failing layout tests**

For each approved `layout_type`, render a card with 3 sections and 7 sections. Assert `format_name`, `title`, every section label/value, and `footer` are visible.

- [ ] **Step 2: Implement layout dispatcher**

`GeneratedCard` switches on `layout_type`. Unknown layout should render the `receipt` layout only if backend sends invalid data during local development; production backend validation should prevent this.

- [ ] **Step 3: Implement result/history/weekly screens**

Allow Weekly Best submission only after explicit confirmation. Public weekly cards render only anonymized approved card JSON.

- [ ] **Step 4: Run tests**

Run:

```bash
cd frontend && flutter test test/generated_card_test.dart test/weekly_best_flow_test.dart
```

Expected: pass when Flutter is installed.

## Task 11: Documentation, Deployment, And Final Verification

**Files:**
- Modify: `README.md`
- Modify: `.env.example`
- Modify: `deploy/docker-compose.example.yml`
- Modify: `deploy/nginx.example.conf`
- Modify: `docs/TASKS.md`
- Modify: `docs/API_SPEC.md`
- Modify: `docs/DATABASE_SCHEMA.md`
- Modify: `docs/DEPLOYMENT_PERSONAL_SERVER.md`

- [ ] **Step 1: Update env docs**

Document:

- `JWT_SECRET_KEY`
- `ACCESS_TOKEN_EXPIRE_DAYS=7`
- `PASSWORD_RESET_TOKEN_EXPIRE_MINUTES=60`
- `FRONTEND_BASE_URL`
- SMTP variables
- Lemon Squeezy variables
- Grok variables

- [ ] **Step 2: Update API docs**

Add auth token response, password reset endpoints, checkout success/cancel URLs, webhook custom data rule, usage response, receipt card schema, Weekly Best schemas, and public weekly response.

- [ ] **Step 3: Run backend verification**

Run:

```bash
backend/.venv/bin/python -m pytest -q
```

Expected: all backend tests pass.

- [ ] **Step 4: Run frontend verification**

Run:

```bash
cd frontend && flutter test
```

Expected: all Flutter tests pass when Flutter is installed.

- [ ] **Step 5: Manual smoke test**

Run backend:

```bash
backend/.venv/bin/python -m uvicorn app.main:app --reload --app-dir backend
```

Run frontend:

```bash
cd frontend && flutter run -d chrome --dart-define=API_BASE_URL=http://localhost:8000/api
```

Smoke path:

1. register
2. land on pricing
3. create checkout URL in test mode
4. process webhook fixture
5. refresh entitlement
6. generate from rant
7. view card
8. soft-delete receipt
9. submit another receipt to Weekly Best
10. confirm public gallery hides unapproved submission

## Implementation Notes

- Do not implement regeneration in MVP.
- Do not add frontend-side AI API calls.
- Do not add Firebase, Supabase, Google Cloud, Vercel, Netlify, Clerk, Stripe, Apple IAP, or Google Play Billing.
- Keep `XAI_API_KEY` backend-only.
- Keep user raw rant private. Public rows store anonymized generated card JSON only.
- Use explicit `git add` paths; never stage `.env`, SQLite databases, `.venv`, or generated build output.

## Agent Review Integration

- Backend agent finding: reorder work so auth, entitlements, payments, and usage gates exist before hosted generation is usable.
- AI/schema agent finding: reject user rant over 500 chars, fallback on invalid model structure, trim only generated strings.
- Frontend agent finding: define explicit API response shapes before UI work and keep 10 layouts behind one card dispatcher.
