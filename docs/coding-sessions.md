# RageReceipt Coding Sessions

This tracker splits the paid hosted MVP into context-window-sized coding sessions. Use it with the detailed implementation plan in `docs/superpowers/plans/2026-07-09-ragereceipt-paid-mvp.md`.

## Session Status Tracker

Allowed status values:

- `done`
- `next session`
- `in queue`

Current status:

| Phase | Status | Notes |
| --- | --- | --- |
| Phase 1: Backend data model, schemas, auth, and password reset | `done` | Implementation commit `9625d3c`. Required Phase 1 tests: 31 passed. Full backend suite: 35 passed. `ruff check backend`: passed. |
| Phase 2: Paid entitlement, usage limits, and Lemon Squeezy | `done` | Implementation commit `b3c80fa`. Required Phase 2 tests: 33 passed. Full backend suite: 70 passed. `ruff check backend`: passed. |
| Phase 3: Safety, template fallback, Grok, and receipt APIs | `next session` | Start here after verified Phase 2 commit `b3c80fa`. |
| Phase 4: Flutter paid app flow and generated card layouts | `in queue` | Start only after Phase 3 is done and verified. |
| Phase 5: Weekly Best, deployment docs, and final smoke test | `in queue` | Start only after Phase 4 is done and verified. |

After finishing any phase, update this status tracker before ending the session:

- Change the completed phase status to `done`.
- Change the next phase status from `in queue` to `next session`.
- Add a short note with the completion commit, test commands, and test result.
- Do not mark a phase `done` while tests or lint are failing.

## Global Rules

- Use a non-main branch.
- Do not commit `.env`, credential files, SQLite databases, virtualenvs, caches, build outputs, or generated secrets.
- Keep `XAI_API_KEY` backend-only.
- Hosted generation requires an active paid entitlement; GitHub/MIT self-hosting remains allowed.
- Do not add anonymous hosted generation or a hosted free generation tier.
- Do not implement regeneration in MVP.
- Keep receipt/public data private by default; never publish raw rant input.
- Use explicit `git add` paths.

## Required Verification

Backend phases:

```bash
backend/.venv/bin/python -m pytest -q
backend/.venv/bin/ruff check backend
```

If `ruff` is missing in the local virtualenv, run:

```bash
backend/.venv/bin/python -m pip install -r backend/requirements.txt
```

Frontend phases:

```bash
cd frontend
/Users/tanvir/dev/flutter/bin/flutter analyze
/Users/tanvir/dev/flutter/bin/flutter test
```

On this machine, the Flutter SDK is at `/Users/tanvir/dev/flutter`. If Flutter
is unavailable in a future environment, record that blocker in this tracker and
still run all backend checks.

Full final verification:

```bash
backend/.venv/bin/python -m pytest -q
backend/.venv/bin/ruff check backend
cd frontend && /Users/tanvir/dev/flutter/bin/flutter analyze && /Users/tanvir/dev/flutter/bin/flutter test
```

## Phase 1: Backend Data Model, Schemas, Auth, And Password Reset

**Goal:** Establish the backend foundation: real SQLAlchemy tables, API schemas, email/password auth, JWT access tokens, and password reset.

**Scope:**

- Implement SQLAlchemy models for current `sql/schema.sql`.
- Add missing tables/fields for `password_reset_tokens` and provider token metadata.
- Create backend Pydantic schemas for auth, receipt card, payment, and usage responses.
- Implement email/password register/login/me.
- Implement 8-character password minimum.
- Implement JWT bearer access token only, expiring after 7 days.
- Implement password reset request/confirm with SMTP when configured and log fallback when missing.
- Store only password reset token hashes.
- Add tests for model creation, receipt-card validation, auth, and password reset.

**Out of scope:**

- Lemon Squeezy checkout or webhooks.
- Paid entitlement enforcement.
- Receipt generation.
- Flutter auth UI.

**Required verification:**

```bash
backend/.venv/bin/python -m pytest backend/tests/test_models_schema.py backend/tests/test_receipt_schema.py backend/tests/test_auth.py backend/tests/test_password_reset.py -q
backend/.venv/bin/python -m pytest -q
backend/.venv/bin/ruff check backend
```

**Expected phase summary:**

- List auth/schema files changed.
- Include token expiry behavior.
- Include password reset SMTP/log behavior.
- Include test and Ruff results.
- Commit and push the phase.

## Phase 2: Paid Entitlement, Usage Limits, And Lemon Squeezy

**Goal:** Make hosted access paid-only by enforcing entitlement and quota before any generation work can run.

**Scope:**

- Implement entitlement service.
- Implement UTC-day usage limiter with 10 receipts/day for monthly/yearly plans.
- Implement `GET /api/usage/me`.
- Implement Lemon Squeezy checkout endpoint.
- Pass local `user_id` in Lemon Squeezy custom data.
- Implement webhook signature verification.
- Store webhook events idempotently.
- Upsert orders/subscriptions/entitlements from subscription and payment events.
- Keep cancelled subscriptions active until `current_period_end`.
- Add tests for entitlement, usage, checkout, webhook signatures, and webhook idempotency.

**Out of scope:**

- Grok calls.
- Template fallback generation.
- Flutter pricing UI.
- Weekly Best.

**Required verification:**

```bash
backend/.venv/bin/python -m pytest backend/tests/test_entitlements.py backend/tests/test_usage_limiter.py backend/tests/test_payments_checkout.py backend/tests/test_payments_webhook.py -q
backend/.venv/bin/python -m pytest -q
backend/.venv/bin/ruff check backend
```

**Expected phase summary:**

- List entitlement/payment files changed.
- Confirm unpaid and anonymous hosted users cannot generate.
- Confirm cancelled subscription grace behavior.
- Include test and Ruff results.
- Commit and push the phase.

## Phase 3: Safety, Template Fallback, Grok, And Receipt APIs

**Goal:** Implement paid receipt generation using safety checks, Grok/xAI, strict flexible-card validation, and template fallback.

**Scope:**

- Implement safety/PII scanner.
- Reject generation-danger content.
- Add deterministic template fallback that returns valid flexible card schema.
- Implement Grok client with timeout, one retry, strict JSON parsing, and no raw user-facing provider errors.
- Implement receipt generation orchestration in the required order: auth, rant length, safety, entitlement, quota, Grok, fallback, receipt insert, usage insert.
- Use the Phase 2 atomic quota reservation before generation; complete it only
  after receipt persistence and release it on every failed generation path.
- Reject rants over 500 chars with `422`.
- Store token/usage metadata when available.
- Implement receipt history and soft delete.
- Add tests for safety, fallback, Grok fallback, paid generation gate, history, and soft delete.

**Out of scope:**

- Flutter generated-card layouts.
- Weekly Best public gallery.
- Admin UI.

**Required verification:**

```bash
backend/.venv/bin/python -m pytest backend/tests/test_safety.py backend/tests/test_template_fallback.py backend/tests/test_grok_client.py backend/tests/test_receipts_generate.py backend/tests/test_receipts_history_delete.py -q
backend/.venv/bin/python -m pytest -q
backend/.venv/bin/ruff check backend
```

**Expected phase summary:**

- List generation/safety/receipt files changed.
- Confirm Grok is never called for unpaid, anonymous, or over-quota users.
- Confirm fallback behavior.
- Include test and Ruff results.
- Commit and push the phase.

## Phase 4: Flutter Paid App Flow And Generated Card Layouts

**Goal:** Build the Flutter MVP flow for auth, pricing, paid generation, usage display, and flexible generated-card rendering.

**Scope:**

- Add typed Flutter models for auth token, usage, receipt card, receipt, public receipt.
- Expand API client for auth, checkout, usage, receipt generation, history, delete, Weekly Best submission, and public weekly reads.
- Implement session controller.
- Implement auth screen.
- Show pricing screen after signup/login when entitlement is inactive.
- Open Lemon Squeezy hosted checkout URL.
- Implement generate screen with one rant input, 500-char cap, quota display, and no structured category/style/mood controls.
- Implement result screen.
- Implement `GeneratedCard` dispatcher and 10 layout widgets: receipt, review, warning label, ticket, invoice, report, prescription, certificate, notice, scorecard.
- Add widget/model tests for paid flow and layouts.

**Out of scope:**

- Backend feature work.
- Native app store payments.
- Regeneration.

**Required verification:**

```bash
cd frontend
/Users/tanvir/dev/flutter/bin/flutter analyze
/Users/tanvir/dev/flutter/bin/flutter test
```

Also run backend checks after any API contract adjustment:

```bash
backend/.venv/bin/python -m pytest -q
backend/.venv/bin/ruff check backend
```

**Expected phase summary:**

- List Flutter screens/models/widgets changed.
- Confirm unpaid users see pricing instead of generation.
- Confirm all 10 layouts render.
- Include Flutter analyzer/test results and backend results if backend changed.
- Commit and push the phase.

## Phase 5: Weekly Best, Deployment Docs, And Final Smoke Test

**Goal:** Finish MVP public opt-in/public gallery behavior and make the project deployable on the personal server path.

**Scope:**

- Implement Weekly Best opt-in backend and Flutter UI.
- Store anonymized generated card JSON only.
- Add public weekly gallery for admin-approved, non-takedown cards.
- Add minimal admin approval/takedown mechanics if needed for MVP operation.
- Update README, API docs, database docs, deployment docs, `.env.example`, Docker Compose, and nginx example.
- Run full backend and frontend verification.
- Perform a manual smoke test path from register to pricing to entitlement refresh to generate to soft delete to Weekly Best submission.

**Out of scope:**

- Complex admin dashboard.
- Analytics.
- Any new payment provider.
- Any free hosted generation tier.

**Required verification:**

```bash
backend/.venv/bin/python -m pytest -q
backend/.venv/bin/ruff check backend
cd frontend && /Users/tanvir/dev/flutter/bin/flutter analyze && /Users/tanvir/dev/flutter/bin/flutter test
```

Manual smoke test:

1. Register.
2. Land on pricing.
3. Create checkout URL in test mode.
4. Process webhook fixture.
5. Refresh entitlement.
6. Generate from rant.
7. View generated card.
8. Soft-delete receipt.
9. Submit another receipt to Weekly Best.
10. Confirm public gallery hides unapproved submission.

**Expected phase summary:**

- List Weekly Best and deployment files changed.
- Include full verification results.
- Include manual smoke test result.
- Commit and push the phase.

## New-Session Prompt

```text
Read every file in the docs folder first:
- docs/PRD.md
- docs/TECH_SPEC.md
- docs/API_SPEC.md
- docs/DATABASE_SCHEMA.md
- docs/AI_GENERATION_STRATEGY.md
- docs/GROK_INTEGRATION.md
- docs/PAYMENT_STRATEGY.md
- docs/USAGE_LIMITS.md
- docs/SAFETY_POLICY.md
- docs/TASKS.md
- docs/superpowers/plans/2026-07-09-ragereceipt-paid-mvp.md
- docs/coding-sessions.md

Then start the phase marked `next session` in docs/coding-sessions.md.
Use a non-main branch.
After coding, run the required backend tests and Ruff for backend changes.
For frontend phases, run Flutter analyzer and tests.
If tests fail, fix and rerun until they pass.
Before ending, update docs/coding-sessions.md status tracker, summarize changed files and test results, commit, and push.
```
