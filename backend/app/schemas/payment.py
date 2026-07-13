from typing import Literal

from pydantic import BaseModel


Plan = Literal["supporter_monthly_1_usd", "supporter_yearly_10_usd"]


class CheckoutRequest(BaseModel):
    plan: Plan


class CheckoutResponse(BaseModel):
    checkout_url: str
