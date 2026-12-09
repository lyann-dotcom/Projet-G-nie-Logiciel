"""Worker d'ingestion périodique : ``python -m app.ingestion.worker``."""

from __future__ import annotations

import logging
import signal
import threading

from app.core.config import Settings, get_settings
from app.core.database import Database
from app.ingestion.models import ProcessingReport
from app.ingestion.opensky import OpenSkyClient, RateLimitedError
from app.ingestion.processor import ObservationProcessor
from app.ingestion.simulator import FlightSimulator
from app.ingestion.source import StateSource
from app.rules import RuleEngine
from app.utils.time import utcnow

logger = logging.getLogger("aerosafe.worker")


class IngestionWorker:
    def __init__(
        self,
        source: StateSource,
        database: Database,
        engine: RuleEngine | None = None,
        interval_seconds: int = 15,
        cooldown_seconds: int = 300,
        retention_hours: int = 48,
    ) -> None:
        self._source = source
        self._database = database
        self._engine = engine or RuleEngine()
        self._interval = interval_seconds
        self._cooldown = cooldown_seconds
        self._retention_hours = retention_hours
        self._stop = threading.Event()
        self._cycles = 0

    def run_once(self) -> ProcessingReport:
        states = self._source.fetch()
        with self._database.session_scope() as session:
            processor = ObservationProcessor(session, self._engine, self._cooldown)
            report = processor.process_batch(states)
            self._cycles += 1
            if self._cycles % 240 == 0:  # purge périodique
                processor.purge_older_than(self._retention_hours, utcnow())
        return report

    def run_forever(self) -> None:
        logger.info("Worker démarré (intervalle %ss)", self._interval)
        while not self._stop.is_set():
            wait = self._interval
            try:
                report = self.run_once()
                logger.info(
                    "reçus=%d stockés=%d ignorés=%d alertes=%d",
                    report.received, report.stored, report.skipped, report.alerts,
                )
            except RateLimitedError as exc:
                logger.warning("%s", exc)
                wait = max(wait, exc.retry_after)
            except Exception:  # le worker ne doit jamais s'arrêter sur une erreur ponctuelle
                logger.exception("Échec du cycle d'ingestion")
            self._stop.wait(wait)
        self._source.close()

    def stop(self, *_: object) -> None:
        self._stop.set()


def build_source(settings: Settings) -> StateSource:
    if settings.ingestion_source == "simulation":
        return FlightSimulator(
            flights=settings.simulation_flights,
            interval_seconds=settings.ingestion_interval_seconds,
        )
    return OpenSkyClient(settings)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    settings = get_settings()
    database = Database(settings.database_url)
    if settings.auto_create_tables:
        database.create_all()
    worker = IngestionWorker(
        source=build_source(settings),
        database=database,
        interval_seconds=settings.ingestion_interval_seconds,
        cooldown_seconds=settings.alert_cooldown_seconds,
        retention_hours=settings.observation_retention_hours,
    )
    signal.signal(signal.SIGTERM, worker.stop)
    signal.signal(signal.SIGINT, worker.stop)
    worker.run_forever()


if __name__ == "__main__":
    main()
