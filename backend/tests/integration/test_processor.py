"""Pipeline d'ingestion : stockage, détection, traçabilité (BNF3) et anti-doublon."""

from __future__ import annotations

from datetime import timedelta

from app.core.database import Database
from app.ingestion import FlightSimulator, IngestionWorker, ObservationProcessor, StateVector
from app.models import Alert, Observation
from app.rules import RuleEngine
from app.services import Seeder
from app.utils.time import utcnow


def state(icao24: str, t, **overrides) -> StateVector:
    data = dict(
        icao24=icao24, callsign="AFR1234", origin_country="France", timestamp=t,
        time_position=t - timedelta(seconds=2), last_contact=t - timedelta(seconds=1),
        longitude=2.35, latitude=48.85, altitude=10000.0, on_ground=False,
        velocity=230.0, heading=90.0,
    )
    data.update(overrides)
    return StateVector(**data)


def seeded_session(database: Database, settings):
    from app.core.security import PasswordHasher

    database.create_all()
    session = database.create_session()
    Seeder(session, PasswordHasher(4), settings).run()
    return session


def test_altitude_jump_creates_traced_alert(database, settings):
    session = seeded_session(database, settings)
    processor = ObservationProcessor(session, RuleEngine())
    t0 = utcnow()

    processor.process_batch([state("394a01", t0)])
    report = processor.process_batch(
        [state("394a01", t0 + timedelta(seconds=10), altitude=10600.0)]  # 60 m/s > 25
    )

    assert report.stored == 1 and report.alerts == 1
    alert = session.query(Alert).one()
    assert alert.code_regle == "R3"
    assert alert.valeur_observee == 60.0  # valeur observée conservée
    assert alert.seuil_applique == 25.0  # seuil actif conservé
    assert alert.criticite == "MOYEN"
    assert alert.acquittee is False


def test_cooldown_prevents_alert_spam(database, settings):
    session = seeded_session(database, settings)
    processor = ObservationProcessor(session, RuleEngine(), cooldown_seconds=300)
    t0 = utcnow()
    processor.process_batch([state("394a01", t0)])
    processor.process_batch([state("394a01", t0 + timedelta(seconds=10), altitude=10600.0)])
    processor.process_batch([state("394a01", t0 + timedelta(seconds=20), altitude=11200.0)])
    assert session.query(Alert).count() == 1


def test_duplicate_contact_is_skipped(database, settings):
    session = seeded_session(database, settings)
    processor = ObservationProcessor(session, RuleEngine())
    t0 = utcnow()
    first = state("394a01", t0)
    processor.process_batch([first])
    report = processor.process_batch(
        [state("394a01", t0 + timedelta(seconds=15), last_contact=first.last_contact,
               time_position=first.time_position)]
    )
    assert report.skipped == 1
    assert session.query(Observation).count() == 1


def test_state_without_position_is_skipped(database, settings):
    session = seeded_session(database, settings)
    report = ObservationProcessor(session, RuleEngine()).process_batch(
        [state("394a01", utcnow(), latitude=None, longitude=None)]
    )
    assert report.skipped == 1 and report.stored == 0


def test_r1_triggers_on_stale_contact(database, settings):
    session = seeded_session(database, settings)
    t0 = utcnow()
    ObservationProcessor(session, RuleEngine()).process_batch(
        [state("394a01", t0, last_contact=t0 - timedelta(seconds=600))]
    )
    assert session.query(Alert).one().code_regle == "R1"


def test_disabled_rule_does_not_alert(database, settings):
    session = seeded_session(database, settings)
    from app.repositories import RuleRepository

    RuleRepository(session).get("R3").actif = False
    session.commit()
    processor = ObservationProcessor(session, RuleEngine())
    t0 = utcnow()
    processor.process_batch([state("394a01", t0)])
    processor.process_batch([state("394a01", t0 + timedelta(seconds=10), altitude=10900.0)])
    assert session.query(Alert).count() == 0


def test_worker_run_once_with_simulator(database, settings):
    seeded_session(database, settings).close()
    worker = IngestionWorker(FlightSimulator(flights=5, seed=1), database)
    report = worker.run_once()
    assert report.received == 5 and report.stored == 5


def test_purge_removes_old_observations(database, settings):
    session = seeded_session(database, settings)
    processor = ObservationProcessor(session, RuleEngine())
    now = utcnow()
    processor.process_batch([state("394a01", now - timedelta(hours=72))])
    processor.process_batch([state("bbbbbb", now)])
    assert processor.purge_older_than(48, now) == 1
    assert session.query(Observation).count() == 1
