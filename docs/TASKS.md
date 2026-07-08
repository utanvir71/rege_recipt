# Implementation Tasks

## Phase 0 — Skeleton

- Create backend FastAPI project
- Create Flutter project
- Add env config
- Add SQLite connection
- Add basic health route
- Add README run instructions

## Phase 1 — Auth and receipts

- Add user register/login
- Add receipt model
- Add template fallback generator
- Add generate endpoint using fallback only
- Add Flutter generate screen

## Phase 2 — Grok integration

- Add Grok client
- Add strict JSON schema validation
- Add AI + template hybrid generator
- Add fallback on failure
- Add safety filter
- Add tests for generated schema

## Phase 3 — Usage limits

- Add usage_events table
- Unpaid/anonymous limit: 0 receipts
- Paid limit: 10/day
- Add remaining quota display
- Add tests for limit logic

## Phase 4 — Lemon Squeezy

- Add checkout endpoint
- Add webhook endpoint
- Verify signature
- Store webhook idempotently
- Update entitlement status
- Add pricing screen

## Phase 5 — Weekly Best Receipt

- Add opt-in flow
- Add anonymized public receipt table
- Add admin approval flag
- Add public gallery endpoint

## Phase 6 — Deploy

- Dockerfile
- docker-compose example
- nginx example
- backup guide
- production checklist
