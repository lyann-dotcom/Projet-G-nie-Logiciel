from __future__ import annotations

from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.ml import AnomalyScorer
from app.repositories import AircraftRepository, AlertRepository, ObservationRepository
from app.schemas.anomaly import AnomalyPoint, AnomalyReport
from app.utils.time import utcnow


class AnomalyService:
    """BF10 (optionnel) : score IA comparé aux alertes du moteur de règles."""

    def __init__(self, session: Session, scorer: AnomalyScorer | None = None) -> None:
        self._aircraft = AircraftRepository(session)
        self._observations = ObservationRepository(session)
        self._alerts = AlertRepository(session)
        self._scorer = scorer or AnomalyScorer()

    def report(self, icao24: str, hours: int = 24) -> AnomalyReport:
        aircraft = self._aircraft.get(icao24)
        if aircraft is None:
            raise NotFoundError(f"Aéronef {icao24.lower()} introuvable")
        since = utcnow() - timedelta(hours=hours)
        observations = self._observations.list_since(aircraft.icao24, since)
        rule_times = {a.horodatage for a in self._alerts.list_for_aircraft_since(aircraft.icao24, since)}

        scored = self._scorer.score(observations)
        points = [
            AnomalyPoint(
                horodatage=p.horodatage,
                score=round(p.score, 4),
                is_anomaly=p.is_anomaly,
                regle_declenchee=p.horodatage in rule_times,
            )
            for p in scored
        ]
        return AnomalyReport(
            icao24=aircraft.icao24,
            nb_points=len(points),
            nb_anomalies_ia=sum(p.is_anomaly for p in points),
            nb_alertes_regles=len(rule_times),
            concordance=sum(p.is_anomaly and p.regle_declenchee for p in points),
            points=points,
        )
