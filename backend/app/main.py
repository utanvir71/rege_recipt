from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.api import (
    routes_auth,
    routes_payments,
    routes_public,
    routes_receipts,
    routes_usage,
)
from app.core.config import get_settings
from app.db.session import SessionLocal, init_database

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.include_router(routes_auth.router, prefix=settings.api_prefix)
app.include_router(routes_receipts.router, prefix=settings.api_prefix)
app.include_router(routes_payments.router, prefix=settings.api_prefix)
app.include_router(routes_public.router, prefix=settings.api_prefix)
app.include_router(routes_usage.router, prefix=settings.api_prefix)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    with SessionLocal() as db:
        db.execute(text("SELECT 1")).scalar_one()

    return {
        "status": "ok",
        "service": settings.app_name,
        "database": "ok",
        "api_prefix": settings.api_prefix,
    }
