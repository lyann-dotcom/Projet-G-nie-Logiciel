from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class AlertOut(BaseModel):
    id: int
    icao24: str
    rule: str
    timestamp: datetime
    observed_value: float
    threshold: float
    criticality: str | None = None
    message: str
    status: str


class AlertListResponse(BaseModel):
    items: list[AlertOut]
    total: int
    limit: int
    offset: int


class AlertStatusUpdate(BaseModel):
    status: Literal["nouvelle", "acquittee", "resolue"]


class RuleOut(BaseModel):
    id: str
    name: str
    description: str
    threshold: float
    unit: str
    enabled: bool
    updated_at: datetime


class RuleUpdate(BaseModel):
    threshold: float | None = Field(None, gt=0)
    enabled: bool | None = None


class DashboardSummary(BaseModel):
    aircraft_count: int
    alerts_total: int
    alerts_open: int
    rules_enabled: int


class AlertsByRule(BaseModel):
    rule: str
    name: str
    count: int
