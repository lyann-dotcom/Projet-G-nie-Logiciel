"""Objets du domaine du moteur de règles (indépendants de l'ORM et de FastAPI)."""

from __future__ import annotations

import enum
from dataclasses import dataclass
from datetime import datetime


class Severity(enum.StrEnum):
    FAIBLE = "FAIBLE"
    MOYEN = "MOYEN"
    CRITIQUE = "CRITIQUE"


@dataclass(frozen=True, slots=True)
class ObservationSnapshot:
    """État d'un aéronef à l'instant ``timestamp`` (altitude en m, vitesse en m/s, cap en °)."""

    icao24: str
    timestamp: datetime
    altitude: float | None = None
    speed: float | None = None
    heading: float | None = None
    time_position: datetime | None = None
    last_contact: datetime | None = None
    on_ground: bool = False


@dataclass(frozen=True, slots=True)
class RuleConfig:
    """Paramétrage dynamique d'une règle (stocké en base, modifiable par le Superviseur)."""

    code: str
    threshold: float
    active: bool = True


@dataclass(frozen=True, slots=True)
class Detection:
    """Résultat d'une règle déclenchée."""

    rule_code: str
    observed_value: float
    threshold: float
    severity: Severity
    message: str
