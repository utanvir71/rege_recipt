# Usage Limits

## Limits

Unpaid or anonymous:
- 0 receipts
- must purchase a supporter plan before generation

Paid monthly:
- $1/month billed monthly
- 10 receipts per day

Paid yearly:
- $10/year billed yearly
- 10 receipts per day

## Server-side enforcement

Frontend may display remaining quota, but backend is the source of truth.

Before generation, backend must check:
- authenticated user
- active paid entitlement status
- current daily usage count
- cooldown/rate limit if needed

## Counting rules

A receipt counts when:
- Grok generation succeeds
- template fallback succeeds
- user presses regenerate

A receipt should not count when:
- input is rejected by safety before generation
- payment entitlement check fails
- server fails before generation starts

## Suggested logic

Unpaid users:
- Reject generation before AI/template work starts.
- Return an entitlement-required response with checkout options.

Paid users:
- Count receipts created since start of current UTC day.

## Abuse protection

- Max input length: 500 chars
- Max output tokens: 250
- Max output words: 180
- Optional per-minute throttle: 5 generation attempts per minute
