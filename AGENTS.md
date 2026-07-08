# AGENTS.md — Codex Rules for RageReceipt

You are coding RageReceipt. Follow these rules exactly.

## Core product

RageReceipt is a comedy rage dump app. A user writes a short rant. The backend
generates a funny structured card using a controlled AI + template hybrid
system.

The app must be funny, safe, cheap to run, and self-hostable.

## Stack rules

Use:
- Python FastAPI backend
- Flutter frontend
- SQLite for MVP
- Lemon Squeezy hosted checkout
- Grok/xAI API for receipt generation
- Template fallback if Grok fails
- Docker/uvicorn/nginx deployment examples for personal server

Do not use:
- TypeScript/Next.js/React for the MVP
- Firebase
- Supabase
- Google Cloud
- Vercel
- Netlify
- Clerk
- Native App Store or Google Play payments for MVP
- Any frontend-side AI API call

## Pricing and limits

Supporter monthly:
- $1/month billed monthly
- 10 receipts/day

Supporter yearly:
- $10/year billed yearly
- 10 receipts/day

There is no free hosted generation and no anonymous generation. Users must have
an active paid entitlement before generating receipts.

Never implement unlimited AI generation.

## AI rules

Grok/xAI API must only be called from the backend.

Backend must:
- enforce usage limits before generation
- cap input at 500 characters
- use strict output schema
- trim generated output
- store token/usage metadata if available
- fallback to templates if Grok fails
- never expose `XAI_API_KEY` to Flutter

AI output must follow this JSON shape:

```json
{
  "layout_type": "receipt",
  "format_name": "Emotional Damage Receipt",
  "title": "...",
  "sections": [
    { "label": "...", "value": "..." }
  ],
  "footer": "..."
}
```

`layout_type` must be one of: `receipt`, `review`, `warning_label`, `ticket`,
`invoice`, `report`, `prescription`, `certificate`, `notice`, `scorecard`.
`format_name` can be AI-invented. Backend must validate and trim every field.

## Privacy rules

- Receipts are private by default.
- Weekly Best Receipt requires explicit opt-in.
- Never publish raw input.
- Public content must use an anonymized version.
- Add deletion support.
- Add public takedown flag.
- Add PII/safety scanner before public submission.

## Coding rules

- Keep code simple and readable.
- Prefer boring stable architecture.
- Add tests for usage limits, entitlement checks, and webhook idempotency.
- Use environment variables for secrets.
- No fake production secrets.
- Build in phases. Do not build everything at once.
