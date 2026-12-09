"""Pipeline de traitement : stockage des observations + détection d'anomalies."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import timedelta

from sqlalchemy.orm import Session

from app.ingestion.models import ProcessingReport, StateVector
from app.models import Alert, Observation
from app.repositories import (
    AircraftRepository,
    AlertRepository,
    ObservationRepository,
    RuleRepository,
)
from app.rules import ObservationSnapshot, RuleConfig, RuleEngine


def snapshot_from_state(state: StateVector) -> ObservationSnapshot:
    return ObservationSnapshot(
        icao24=state.icao24,
        timestamp=state.timestamp,
        altitude=state.altitude,
        speed=state.velocity,
        heading=state.heading,
        time_position=state.time_position,
        last_contact=state.last_contact,
        on_ground=state.on_ground,
    )


def snapshot_from_observation(obs: Observation) -> ObservationSnapshot:
    return ObservationSnapshot(
        icao24=obs.icao24,
        timestamp=obs.horodatage,
        altitude=obs.altitude,
        speed=obs.vitesse,
        heading=obs.cap,
        time_position=obs.time_position,
        last_contact=obs.dernier_contact,
        on_ground=obs.en_sol,
    )


class ObservationProcessor:
    """Pour chaque état reçu : upsert de l'aéronef, insertion, puis évaluation des règles."""

    def __init__(self, session: Session, engine: RuleEngine, cooldown_seconds: int = 300) -> None:
        self._session = session
        self._engine = engine
        self._cooldown = timedelta(seconds=cooldown_seconds)
        self._aircraft = AircraftRepository(session)
        self._observations = ObservationRepository(session)
        self._alerts = AlertRepository(session)
        self._rules = RuleRepository(session)

    def process_batch(self, states: Iterable[StateVector]) -> ProcessingReport:
        report = ProcessingReport()
        configs = self._load_configs()  # seuils relus à chaque lot : modifiables à chaud
        for state in states:
            report.received += 1
            alerts = self._process_state(state, configs)
            if alerts is None:
                report.skipped += 1
                continue
            report.stored += 1
            report.alerts += len(alerts)
        self._session.commit()
        return report

    def purge_older_than(self, hours: int, now) -> int:
        deleted = self._observations.purge_before(now - timedelta(hours=hours))
        self._session.commit()
        return deleted

    # ------------------------------------------------------------------
    def _load_configs(self) -> dict[str, RuleConfig]:
        return {
            r.code: RuleConfig(code=r.code, threshold=r.seuil, active=r.actif)
            for r in self._rules.list_all()
        }

    def _process_state(
        self, state: StateVector, configs: dict[str, RuleConfig]
    ) -> list[Alert] | None:
        """Renvoie la liste des alertes créées, ou ``None`` si l'état est ignoré."""
        if state.latitude is None or state.longitude is None:
            return None
        previous = self._observations.latest(state.icao24)
        if previous is not None and self._is_duplicate(previous, state):
            return None

        self._aircraft.upsert(state.icao24, state.callsign, state.origin_country, state.timestamp)
        observation = self._observations.add(
            Observation(
                icao24=state.icao24,
                horodatage=state.timestamp,
                latitude=state.latitude,
                longitude=state.longitude,
                altitude=state.altitude,
                vitesse=state.velocity,
                cap=state.heading,
                en_sol=state.on_ground,
                time_position=state.time_position,
                dernier_contact=state.last_contact,
            )
        )

        detections = self._engine.evaluate(
            snapshot_from_observation(observation),
            snapshot_from_observation(previous) if previous else None,
            configs,
        )
        created: list[Alert] = []
        for detection in detections:
            since = observation.horodatage - self._cooldown
            if self._alerts.exists_recent(state.icao24, detection.rule_code, since):
                continue  # anti-spam : une alerte par aéronef et par règle sur la fenêtre
            created.append(
                self._alerts.add(
                    Alert(
                        icao24=state.icao24,
                        code_regle=detection.rule_code,
                        horodatage=observation.horodatage,
                        valeur_observee=detection.observed_value,
                        seuil_applique=detection.threshold,
                        criticite=detection.severity.value,
                        acquittee=False,
                        message=detection.message,
                    )
                )
            )
        return created

    @staticmethod
    def _is_duplicate(previous: Observation, state: StateVector) -> bool:
        """Même contact radio que l'observation précédente : rien de nouveau à stocker."""
        return (
            state.last_contact is not None
            and previous.dernier_contact == state.last_contact
            and previous.time_position == state.time_position
        )
