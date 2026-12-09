from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class StateVector:
    """Vecteur d'état normalisé (source OpenSky ou simulateur)."""

    icao24: str
    callsign: str | None
    origin_country: str | None
    timestamp: datetime  # instant de la requête = « t_actuel »
    time_position: datetime | None
    last_contact: datetime | None
    longitude: float | None
    latitude: float | None
    altitude: float | None  # m
    on_ground: bool
    velocity: float | None  # m/s
    heading: float | None  # ° (true_track)


@dataclass(slots=True)
class ProcessingReport:
    received: int = 0
    stored: int = 0
    skipped: int = 0
    alerts: int = 0
