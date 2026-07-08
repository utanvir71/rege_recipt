# Technical Specification

## Backend

Python FastAPI application.

Core modules:
- Auth
- Receipts
- Usage limits
- Entitlements
- Lemon Squeezy payments
- Grok/xAI generation
- Template fallback
- Safety/PII scanner
- Public weekly receipt review

## Frontend

Flutter app, designed mobile-first. It can be deployed as Flutter web/PWA for MVP.

Core screens:
- Landing
- Login/signup
- Generate receipt
- Result/share card
- Pricing
- Account/usage
- Weekly Best submission confirmation

Generated cards use one of 10 approved layout types, with an AI-invented
`format_name` and flexible labeled sections.

## Database

SQLite for MVP. Use SQLAlchemy or SQLModel. Keep schema portable so PostgreSQL migration is possible later.

## Deployment

Personal server deployment with Docker Compose or direct systemd/uvicorn/nginx.

## Security

- Secrets only in env vars
- AI key only backend-side
- Lemon webhook signatures verified
- Payments idempotent
- Rate limits enforced server-side
- Entitlements checked server-side
