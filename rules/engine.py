"""Orchestration : charge les seuils, applique les règles aux dernières observations de
chaque aéronef et enregistre les alertes (sans doublon)."""
import logging
import time
from datetime import datetime, timedelta, timezone
from itertools import groupby

from sqlalchemy import func, select

import config
from database.models import Alert, Observation, Rule
from database.session import init_db, session_scope
from rules.checks import CHECKS, DETECTION_TIME_RULES, MESSAGES

log = logging.getLogger("rules")


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _criticality(observed, threshold):
    ratio = observed / threshold if threshold else 1
    return "high" if ratio >= 3 else "medium" if ratio >= 1.5 else "low"


def evaluate(session, now=None):
    """Applique les règles et renvoie la liste des nouvelles alertes créées.

    `now` est l'instant de référence des règles R1 et R2. Par défaut, c'est la dernière
    observation reçue (l'horloge des données) et non l'heure réelle : le collecteur n'interroge
    OpenSky que toutes les 2 minutes, donc comparer à l'heure réelle déclencherait R1 et R2
    sur presque tous les aéronefs entre deux collectes.
    """
    now = now or session.scalar(select(func.max(Observation.time)))
    if now is None:
        return []
    thresholds = {r.id: r.threshold for r in session.scalars(select(Rule))}
    since = now - timedelta(minutes=config.RULES_LOOKBACK_MINUTES)
    rows = session.scalars(
        select(Observation).where(Observation.time >= since)
        .order_by(Observation.icao24, Observation.time.desc())
    )
    created = []
    for icao24, group in groupby(rows, key=lambda o: o.icao24):
        latest = list(group)[:2]
        cur, prev = latest[0], latest[1] if len(latest) > 1 else None
        for rule_id, check in CHECKS.items():
            threshold = thresholds.get(rule_id)
            if threshold is None:
                continue
            observed = check(cur, prev, now, threshold)
            if observed is None:
                continue
            # Une seule alerte par aéronef, règle et observation
            already = session.scalar(select(Alert.id).where(
                Alert.icao24 == icao24, Alert.rule == rule_id, Alert.timestamp >= cur.time))
            if already:
                continue
            alert = Alert(
                icao24=icao24, rule=rule_id,
                timestamp=_utcnow() if rule_id in DETECTION_TIME_RULES else cur.time,
                observed_value=round(observed, 2), threshold=threshold,
                criticality=_criticality(observed, threshold),
                message=MESSAGES[rule_id].format(observed=observed, threshold=threshold),
            )
            session.add(alert)
            created.append(alert)
    return created


def run():
    """Boucle infinie : évalue les règles à intervalle régulier."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    init_db()
    while True:
        with session_scope() as session:
            created = evaluate(session)
        log.info("%d nouvelle(s) alerte(s)", len(created))
        time.sleep(config.RULES_INTERVAL_SECONDS)
