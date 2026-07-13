from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.payment import Plan


class UsageResponse(BaseModel):
    plan: Plan | None
    entitlement_status: str
    limit: int = Field(ge=0)
    used: int = Field(ge=0)
    remaining: int = Field(ge=0)
    reset_at: datetime
