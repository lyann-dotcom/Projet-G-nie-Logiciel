from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.ml import AnomalyScorer
from app.models import Observation

T0 = datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC)


def make_obs(i: int, altitude: float, speed: float = 230.0, heading: float = 90.0) -> Observation:
    return Observation(
        id=i, icao24="394a01", horodatage=T0 + timedelta(seconds=15 * i),
        latitude=48.0, longitude=2.0, altitude=altitude, vitesse=speed, cap=heading, en_sol=False,
    )


def test_too_short_history_returns_nothing():
    assert AnomalyScorer(min_samples=20).score([make_obs(i, 10000) for i in range(5)]) == []


def test_outlier_gets_the_highest_score():
    obs = [make_obs(i, 10000 + (i % 3)) for i in range(60)]
    obs[30] = make_obs(30, 14000, speed=400, heading=200)  # point atypique
    scored = AnomalyScorer(contamination=0.05).score(obs)
    assert len(scored) == 60
    worst = max(scored, key=lambda p: p.score)
    assert worst.horodatage == obs[30].horodatage
    assert worst.is_anomaly
