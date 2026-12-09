from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class AircraftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    icao24: str
    callsign: str | None = None
    pays_origine: str | None = None
    derniere_maj: datetime | None = None


class ObservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    icao24: str
    horodatage: datetime
    latitude: float
    longitude: float
    altitude: float | None = None
    vitesse: float | None = None
    cap: float | None = None
    en_sol: bool = False


class AircraftDetail(AircraftOut):
    statut: Literal["EN_VOL", "AU_SOL", "HORS_SIGNAL"]
    alertes_actives: int
    derniere_observation: ObservationOut | None = None


class TrajectoryPoint(BaseModel):
    horodatage: datetime
    latitude: float
    longitude: float
    altitude: float | None = None


class TrajectoryAlert(BaseModel):
    id: int
    code_regle: str
    criticite: str
    horodatage: datetime
    latitude: float | None = None
    longitude: float | None = None
    message: str


class TrajectoryOut(BaseModel):
    icao24: str
    points: list[TrajectoryPoint]
    alertes: list[TrajectoryAlert]


class FlightStats(BaseModel):
    icao24: str
    nb_observations: int
    duree_secondes: float
    distance_km: float
    altitude_min: float | None = None
    altitude_max: float | None = None
    altitude_moyenne: float | None = None
    vitesse_max: float | None = None
    vitesse_moyenne: float | None = None
