# Grok/xAI Integration

## Principle

Grok is a backend-only dependency. The Flutter app must never see the API key.

## Environment variables

```txt
AI_PROVIDER=grok
XAI_API_KEY=...
GROK_MODEL=...
MAX_INPUT_CHARS=500
MAX_OUTPUT_TOKENS=250
AI_TIMEOUT_SECONDS=20
AI_TEMPLATE_FALLBACK=true
```

## Backend service

Create `services/grok_client.py` with:
- configurable model
- timeout
- retry once only
- strict JSON request
- structured error handling

Create `services/receipt_generator.py` with:
- usage limit check
- safety check
- template selection
- Grok call
- JSON validation
- fallback

## Do not

- Do not call Grok from frontend.
- Do not hardcode model name in many files.
- Do not allow unlimited output.
- Do not expose raw error messages to users.
- Do not call Grok for unpaid or anonymous users.

## Example prompt shape

System:
```txt
You generate short comedic fictional cards from user frustration.
Return only valid JSON matching the schema.
Choose exactly one approved layout_type.
Invent a short format_name.
No real names, threats, doxxing, protected-class hate, or harassment.
Tone: funny, dramatic, but not cruel.
End with a tiny reset footer.
```

User payload:
```json
{
  "rant": "My manager gave me extra work again at the end of the shift."
}
```
