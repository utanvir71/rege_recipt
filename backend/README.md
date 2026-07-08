# RageReceipt Backend

FastAPI shell for the RageReceipt MVP.

## Run

```bash
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements.txt
backend/.venv/bin/python -m uvicorn app.main:app --reload --app-dir backend
```

## Test

```bash
backend/.venv/bin/python -m pytest -q
```

Phase 0 only includes config loading, SQLite connectivity, route package
structure, and `/health`. Auth, generation, usage limits, payments, and Grok
integration are later-phase work.
