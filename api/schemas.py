"""Formes des réponses et des requêtes de l'API (contrat avec le frontend)."""
from datetime import datetime
from typing import Annotated, Generic, List, Literal, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

# Dates renvoyées en ISO 8601 UTC avec un « Z » final
UtcDatetime = Annotated[datetime, PlainSerializer(lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                                  return_type=str)]
T = TypeVar("T")
EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class Page(BaseModel, Generic[T]):
    items: List[T]
    total: int
    limit: int
    offset: int


class _FromOrm(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class AircraftOut(_FromOrm):
    icao24: str
    callsign: Optional[str] = None
    origin_country: Optional[str] = None


class ObservationOut(_FromOrm):
    time: UtcDatetime
    lat: float
    lon: float
    altitude: Optional[float] = None
    velocity: Optional[float] = None
    heading: Optional[float] = None
    on_ground: bool


class LineStringGeometry(BaseModel):
    type: Literal["LineString"] = "LineString"
    coordinates: List[List[float]]


class TrajectoryProperties(BaseModel):
    icao24: str
    start: Optional[UtcDatetime] = None
    end: Optional[UtcDatetime] = None
    point_count: int
    times: List[UtcDatetime]
    speeds: List[Optional[float]]
    headings: List[Optional[float]]


class TrajectoryFeature(BaseModel):
    type: Literal["Feature"] = "Feature"
    geometry: LineStringGeometry
    properties: TrajectoryProperties


class StatsOut(BaseModel):
    icao24: str
    observations: int
    start: Optional[UtcDatetime] = None
    end: Optional[UtcDatetime] = None
    duration_min: Optional[float] = None
    altitude_min: Optional[float] = None
    altitude_max: Optional[float] = None
    altitude_mean: Optional[float] = None
    velocity_min: Optional[float] = None
    velocity_max: Optional[float] = None
    velocity_mean: Optional[float] = None


class AlertOut(_FromOrm):
    id: int
    icao24: str
    rule: str
    timestamp: UtcDatetime
    observed_value: float
    threshold: float
    criticality: str
    message: str


class RuleOut(_FromOrm):
    id: str
    description: str
    threshold: float
    unit: str


class RuleUpdate(BaseModel):
    threshold: float = Field(gt=0)


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    email: str = Field(pattern=EMAIL_PATTERN, max_length=255)
    password: str = Field(min_length=8, max_length=72)


class UserOut(_FromOrm):
    id: int
    email: str
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class SwaggerTokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RoleUpdate(BaseModel):
    role: Literal["utilisateur", "superviseur"]


class DashboardSummary(BaseModel):
    aircraft_count: int
    alerts_total: int
    alerts_last_24h: int
    rules_count: int


class AlertsByRule(BaseModel):
    rule: str
    description: str
    count: int
