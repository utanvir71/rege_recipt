from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


LayoutType = Literal[
    "receipt",
    "review",
    "warning_label",
    "ticket",
    "invoice",
    "report",
    "prescription",
    "certificate",
    "notice",
    "scorecard",
]


def trim_generated_string(value: object, max_length: int) -> object:
    if not isinstance(value, str):
        return value
    return value.strip()[:max_length]


class CardSection(BaseModel):
    label: str = Field(min_length=1)
    value: str = Field(min_length=1)

    model_config = ConfigDict(extra="forbid")

    @field_validator("label", mode="before")
    @classmethod
    def trim_label(cls, value: object) -> object:
        return trim_generated_string(value, 28)

    @field_validator("value", mode="before")
    @classmethod
    def trim_value(cls, value: object) -> object:
        return trim_generated_string(value, 120)


class ReceiptCard(BaseModel):
    layout_type: LayoutType
    format_name: str = Field(min_length=1)
    title: str = Field(min_length=1)
    sections: list[CardSection] = Field(min_length=3, max_length=7)
    footer: str = Field(min_length=1)

    model_config = ConfigDict(extra="forbid")

    @field_validator("format_name", mode="before")
    @classmethod
    def trim_format_name(cls, value: object) -> object:
        return trim_generated_string(value, 60)

    @field_validator("title", mode="before")
    @classmethod
    def trim_title(cls, value: object) -> object:
        return trim_generated_string(value, 90)

    @field_validator("footer", mode="before")
    @classmethod
    def trim_footer(cls, value: object) -> object:
        return trim_generated_string(value, 140)


class ReceiptResponse(BaseModel):
    id: str
    generation_provider: Literal["grok", "template_fallback"]
    remaining_quota: int = Field(ge=0)
    card: ReceiptCard


class ReceiptHistoryItem(BaseModel):
    id: str
    generation_provider: str
    card: ReceiptCard
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
