"""Données PROVISOIRES pour développer l'API sans la base de A.

A remplacer par de vraies requêtes quand le schéma de la base sera connu.
"""
from datetime import datetime, timedelta, timezone

_BASE_TIME = datetime(2026, 11, 9, 8, 0, 0, tzinfo=timezone.utc)
_POINTS = 240
_STEP_SECONDS = 15
_LAST_SEEN = _BASE_TIME + timedelta(seconds=(_POINTS - 1) * _STEP_SECONDS)

AIRCRAFT = [
    {
        "icao24": "3944ef",
        "callsign": "AFR123",
        "origin_country": "France",
        "last_seen": _LAST_SEEN,
    },
    {
        "icao24": "4ca7b4",
        "callsign": "RYR456",
        "origin_country": "Ireland",
        "last_seen": _LAST_SEEN,
    },
    {
        "icao24": "a1b2c3",
        "callsign": "UAL789",
        "origin_country": "United States",
        "last_seen": _LAST_SEEN,
    },
]


def list_aircraft(search: str | None = None, country: str | None = None) -> list[dict]:
    items = AIRCRAFT
    if search:
        s = search.lower()
        items = [
            a
            for a in items
            if s in a["icao24"].lower() or s in (a["callsign"] or "").lower()
        ]
    if country:
        c = country.lower()
        items = [a for a in items if c in a["origin_country"].lower()]
    return items


def find_aircraft(icao24: str) -> dict | None:
    key = icao24.lower()
    for a in AIRCRAFT:
        if a["icao24"] == key:
            return a
    return None


def get_observations(icao24: str) -> list[dict] | None:
    """Observations triées de la plus ancienne à la plus récente."""
    key = icao24.lower()
    index = next((i for i, a in enumerate(AIRCRAFT) if a["icao24"] == key), None)
    if index is None:
        return None

    observations = []
    for step in range(_POINTS):
        observations.append(
            {
                "time": _BASE_TIME + timedelta(seconds=step * _STEP_SECONDS),
                "lat": round(48.5 + index * 0.6 + step * 0.003, 5),
                "lon": round(2.0 + index * 0.8 + step * 0.005, 5),
                "altitude": float(min(11000, 500 + step * 60)),
                "velocity": round(180 + min(step, 100) * 1.2, 1),
                "heading": round((60 + index * 40 + step * 0.4) % 360, 1),
                "on_ground": False,
            }
        )
    return observations
