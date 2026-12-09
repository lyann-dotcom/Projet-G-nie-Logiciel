"""Source simulée : permet une démonstration hors-ligne (et de déclencher R1 à R5)."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.ingestion.models import StateVector
from app.ingestion.source import StateSource
from app.utils.time import utcnow

_COUNTRIES = ["France", "Allemagne", "Espagne", "Italie", "Royaume-Uni"]
_PREFIXES = ["AFR", "DLH", "IBE", "EZY", "RYR", "BAW"]
_METERS_PER_DEG = 111_320.0


@dataclass
class _Flight:
    icao24: str
    callsign: str
    country: str
    lat: float
    lon: float
    altitude: float
    speed: float
    heading: float


class FlightSimulator(StateSource):
    """Fait voler quelques avions autour de Paris et injecte des anomalies aléatoires."""

    ANOMALIES = ("R1", "R2", "R3", "R4", "R5")

    def __init__(
        self,
        flights: int = 15,
        anomaly_probability: float = 0.06,
        seed: int | None = None,
        interval_seconds: float = 15.0,
    ) -> None:
        self._rng = random.Random(seed)
        self._anomaly_probability = anomaly_probability
        self._interval = interval_seconds
        self._last_time: datetime | None = None
        self._flights = [self._new_flight(i) for i in range(flights)]

    def _new_flight(self, index: int) -> _Flight:
        r = self._rng
        return _Flight(
            icao24=f"{r.randrange(0x100000, 0xFFFFFF):06x}",
            callsign=f"{_PREFIXES[index % len(_PREFIXES)]}{r.randint(100, 9999)}",
            country=r.choice(_COUNTRIES),
            lat=r.uniform(47.5, 50.0),
            lon=r.uniform(0.5, 4.5),
            altitude=r.uniform(6000, 11500),
            speed=r.uniform(200, 250),
            heading=r.uniform(0, 360),
        )

    def fetch(self) -> list[StateVector]:
        now = utcnow()
        dt = max((now - self._last_time).total_seconds(), 1.0) if self._last_time else self._interval
        self._last_time = now
        return [self._step(flight, now, dt) for flight in self._flights]

    def _step(self, f: _Flight, now: datetime, dt: float) -> StateVector:
        r = self._rng
        # Mouvement nominal : léger bruit sur cap, vitesse et altitude.
        f.heading = (f.heading + r.uniform(-1.5, 1.5)) % 360
        f.speed = max(120.0, f.speed + r.uniform(-1.0, 1.0))
        f.altitude = max(1000.0, f.altitude + r.uniform(-5.0, 5.0) * dt / 15)

        last_contact = now - timedelta(seconds=r.uniform(0.5, 3))
        time_position = now - timedelta(seconds=r.uniform(0.5, 5))

        if r.random() < self._anomaly_probability:
            anomaly = r.choice(self.ANOMALIES)
            if anomaly == "R1":
                last_contact = now - timedelta(seconds=400)
            elif anomaly == "R2":
                time_position = now - timedelta(seconds=250)
            elif anomaly == "R3":
                f.altitude = max(1000.0, f.altitude + r.choice([-1, 1]) * 45.0 * dt)
            elif anomaly == "R4":
                f.speed = max(120.0, f.speed + r.choice([-1, 1]) * 30.0 * dt)
            elif anomaly == "R5":
                f.heading = (f.heading + r.choice([-1, 1]) * 120.0) % 360

        distance = f.speed * dt
        rad = math.radians(f.heading)
        f.lat += distance * math.cos(rad) / _METERS_PER_DEG
        f.lon += distance * math.sin(rad) / (_METERS_PER_DEG * math.cos(math.radians(f.lat)))

        return StateVector(
            icao24=f.icao24,
            callsign=f.callsign,
            origin_country=f.country,
            timestamp=now,
            time_position=time_position,
            last_contact=last_contact,
            longitude=f.lon,
            latitude=f.lat,
            altitude=f.altitude,
            on_ground=False,
            velocity=f.speed,
            heading=f.heading,
        )
