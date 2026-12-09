"""Module IA optionnel : détection d'anomalies non supervisée (Isolation Forest)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

import numpy as np
from sklearn.ensemble import IsolationForest

from app.models import Observation
from app.rules.implementations import HeadingChangeRule


@dataclass(frozen=True, slots=True)
class ScoredPoint:
    horodatage: datetime
    score: float  # 0 (très normal) → 1 (très atypique)
    is_anomaly: bool


class AnomalyScorer:
    """Entraîne un Isolation Forest sur la fenêtre de vol d'un aéronef et score chaque point.

    Variables : altitude, vitesse, cap, puis dérivées d'altitude, de vitesse et de cap par seconde
    (les mêmes grandeurs que les règles R3 à R5, pour pouvoir comparer les deux approches).
    """

    def __init__(
        self,
        contamination: float = 0.05,
        min_samples: int = 20,
        random_state: int = 42,
    ) -> None:
        self._contamination = contamination
        self.min_samples = min_samples
        self._random_state = random_state

    def build_features(self, observations: Sequence[Observation]) -> np.ndarray:
        rows: list[list[float]] = []
        for i, obs in enumerate(observations):
            prev = observations[i - 1] if i > 0 else None
            d_alt = d_speed = d_heading = 0.0
            if prev is not None:
                dt = (obs.horodatage - prev.horodatage).total_seconds()
                if dt > 0:
                    d_alt = ((obs.altitude or 0.0) - (prev.altitude or 0.0)) / dt
                    d_speed = ((obs.vitesse or 0.0) - (prev.vitesse or 0.0)) / dt
                    d_heading = (
                        HeadingChangeRule.angular_difference(obs.cap or 0.0, prev.cap or 0.0) / dt
                    )
            rows.append(
                [obs.altitude or 0.0, obs.vitesse or 0.0, obs.cap or 0.0, d_alt, d_speed, d_heading]
            )
        return np.asarray(rows, dtype=float)

    def score(self, observations: Sequence[Observation]) -> list[ScoredPoint]:
        """Renvoie un score par observation (liste vide si l'historique est trop court)."""
        if len(observations) < self.min_samples:
            return []
        features = self.build_features(observations)
        model = IsolationForest(
            n_estimators=100,
            contamination=self._contamination,
            random_state=self._random_state,
        )
        model.fit(features)
        raw_scores = -model.score_samples(features)  # ∈ ]0, 1[ ; plus grand = plus atypique
        labels = model.predict(features)  # -1 = anomalie
        return [
            ScoredPoint(obs.horodatage, float(score), bool(label == -1))
            for obs, score, label in zip(observations, raw_scores, labels, strict=True)
        ]
