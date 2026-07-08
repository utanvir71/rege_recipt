# AI Generation Strategy

## Decision

RageReceipt uses AI, but only as a controlled comedy generation layer.

Do not let the model control the product.

- layout types
- allowed fields
- length
- safety
- usage limits
- fallback behavior

Grok/xAI chooses a creative format name and fills in short funny sections.

## Generated card schema

```json
{
  "layout_type": "ticket",
  "format_name": "Emotional Parking Citation",
  "title": "...",
  "sections": [
    { "label": "...", "value": "..." }
  ],
  "footer": "..."
}
```

`layout_type` must be one of:
- `receipt`
- `review`
- `warning_label`
- `ticket`
- `invoice`
- `report`
- `prescription`
- `certificate`
- `notice`
- `scorecard`

`format_name` can be invented by AI. The backend must reject or fallback when
`layout_type` is not approved.

Validation limits:
- `format_name`: max 60 characters
- `title`: max 90 characters
- `sections`: 3 to 7 items
- section `label`: max 28 characters
- section `value`: max 120 characters
- `footer`: max 140 characters

## Generation steps

1. User submits one rant paragraph.
2. Backend requires authenticated user with active paid entitlement.
3. Backend checks daily usage limit.
4. Backend truncates input to max 500 characters.
5. Safety/PII scanner checks input.
6. Backend selects approved layout instructions.
7. Backend asks Grok for strict JSON output.
8. Backend validates JSON.
9. Backend trims fields if too long.
10. Backend saves generated receipt.
11. Frontend renders receipt card.

## Fallback

If Grok fails:
- Generate using template fallback.
- Mark `generation_provider = template_fallback`.
- Do not show API errors to user.

## Prompt rules

- No long essays.
- Choose exactly one approved `layout_type`.
- Invent a short `format_name`.
- No direct harassment messages.
- No instructions to contact, threaten, expose, or embarrass someone.
- Keep tone funny and emotionally safe.
- Avoid real names and identifying details.
- End with a small reset line.

## Cost controls

- Unpaid/anonymous: 0 generations
- Paid: 10/day
- Input max: 500 chars
- Output max: 180 words
- Output tokens max: 250
- No regeneration loops without counting against quota
