# Personal Server Deployment

Target server:
- 8 GB RAM
- 120 GB SSD
- i5 4th gen CPU

This is enough because AI runs through Grok API, not locally.

## Recommended deployment

Use Docker Compose or direct uvicorn + nginx.

Services:
- backend FastAPI
- frontend static Flutter web build
- SQLite volume backup
- nginx reverse proxy

## Backups

Back up:
- SQLite database
- `.env`
- uploaded/static share cards if saved

Do not commit `.env`.

## Security checklist

- Use HTTPS
- Use strong admin password
- Do not expose database file
- Keep server updated
- Limit SSH access
- Store API keys only in env vars
- Rotate Grok and Lemon keys if leaked
