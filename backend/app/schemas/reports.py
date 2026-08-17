from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class ReportScheduleIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    metric: str = "sales"
    date_rule: str = "previous_month"
    recipients: list[str] = Field(min_length=1)
    cadence: str = "monthly"
    day_of_month: int = Field(default=1, ge=1, le=28)
    hour: int = Field(default=7, ge=0, le=23)
    is_active: bool = True

    @field_validator("recipients")
    @classmethod
    def _non_empty(cls, v: list[str]) -> list[str]:
        cleaned = [e.strip() for e in v if e.strip()]
        if not cleaned:
            raise ValueError("At least one recipient email is required")
        return cleaned


class ReportScheduleOut(BaseModel):
    id: int
    name: str
    metric: str
    date_rule: str
    recipients: list[str]
    cadence: str
    day_of_month: int
    hour: int
    is_active: bool

    model_config = {"from_attributes": True}
