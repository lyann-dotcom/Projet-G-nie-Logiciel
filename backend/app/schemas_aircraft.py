from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class AircraftOut(BaseModel):
    icao24: str
    callsign: str | None = None
    origin_country: str | None = None
    last_seen: datetime | None = None


class AircraftListResponse(BaseModel):
    items: list[AircraftOut]
    total: int
    limit: int
    offset: int


class ObservationOut(BaseModel):
    time: datetime
    lat: float
    lon: float
    altitude: float | None = None
    velocity: float | None = None
    heading: float | None = None
    on_ground: bool = False


class ObservationListResponse(BaseModel):
    items: list[ObservationOut]
    total: int
    limit: int
    offset: int


class LineStringGeometry(BaseModel):
    type: Literal["LineString"] = "LineString"
    coordinates: list[list[float]]


class TrajectoryProperties(BaseModel):
    icao24: str
    start: datetime | None = None
    end: datetime | None = None
    point_count: int
    times: list[datetime]
    speeds: list[float | None]
    headings: list[float | None]


class TrajectoryFeature(BaseModel):
    type: Literal["Feature"] = "Feature"
    geometry: LineStringGeometry
    properties: TrajectoryProperties


class StatsOut(BaseModel):
    icao24: str
    observations: int
    start: datetime | None = None
    end: datetime | None = None
    duration_min: float | None = None
    altitude_min: float | None = None
    altitude_max: float | None = None
    altitude_mean: float | None = None
    velocity_min: float | None = None
    velocity_max: float | None = None
    velocity_mean: float | None = None
