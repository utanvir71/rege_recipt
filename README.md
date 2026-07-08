# RageReceipt

RageReceipt is a low-cost, self-hosted, open-source comedy rage dump app.

The hosted version is paid-only supportware:
- Supporter Monthly: $1/month billed monthly
- Supporter Yearly: $10/year billed yearly
- Paid limit: max 10 AI receipts per day

Public message:

> You can use RageReceipt for free by downloading it from GitHub and self-hosting it. The hosted app requires a paid supporter plan: $1/month or $10/year.

## Stack

- Backend: Python FastAPI
- Frontend: Flutter using Codex frontend skill
- Hosting: personal/home server
- Database: SQLite for MVP, PostgreSQL optional later
- Payments: Lemon Squeezy hosted checkout + webhooks
- AI: Grok/xAI API through backend only
- Generation: AI + template hybrid with template fallback
- Hosted access: paid entitlement required before generation
- License: MIT

## Phase 0 status

This repo currently contains the Phase 0 skeleton only:

- FastAPI backend app shell
- environment-based config
- SQLite connection helper
- `/health` endpoint
- Flutter web/PWA app shell
- local run and test instructions

Auth, receipt generation, Grok/xAI calls, usage limits, Lemon Squeezy payments,
and Weekly Best Receipt flows are intentionally left for later phases.

## Hard constraints

- No Firebase
- No Supabase
- No Google Cloud
- No Vercel
- No Netlify
- No Clerk
- No native App Store/Google Play billing for MVP
- No AI API key exposed to frontend
- No anonymous or free hosted receipt generation
- No unlimited AI generation

## Backend setup

From the repo root:

```bash
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
cp .env.example .env
```

Keep secret values blank until the phase that needs them. Do not commit `.env`.

Run the API:

```bash
backend/.venv/bin/python -m uvicorn app.main:app --reload --app-dir backend
```

Check health:

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "ok",
  "service": "RageReceipt API",
  "database": "ok",
  "api_prefix": "/api"
}
```

Run backend tests:

```bash
backend/.venv/bin/python -m pytest -q
```

## Frontend setup

Install Flutter, then from the repo root:

```bash
cd frontend
/Users/tanvir/dev/flutter/bin/flutter pub get
/Users/tanvir/dev/flutter/bin/flutter run -d chrome --dart-define=API_BASE_URL=http://localhost:8000/api
```

Run Flutter tests:

```bash
cd frontend
/Users/tanvir/dev/flutter/bin/flutter test
```

The Flutter shell only checks backend health in Phase 0. It does not call AI or
payment APIs.

## Start future phases

Use the prompts in `prompts/` and follow `docs/TASKS.md` one phase at a time.
