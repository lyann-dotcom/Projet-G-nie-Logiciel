"""Boucle de collecte : appelle opensky_client, puis enregistre via `database`."""
import logging
import time

import httpx

import config
from collector import opensky_client
from database.models import Aircraft, Observation
from database.session import init_db, session_scope

log = logging.getLogger("collector")


def store(states, session):
    """Enregistre les aéronefs et les nouvelles observations. Renvoie le nombre d'observations ajoutées."""
    if not states:
        return 0
    known = {a.icao24: a for a in session.query(Aircraft).filter(
        Aircraft.icao24.in_({s["icao24"] for s in states}))}
    oldest = min(s["time"] for s in states)
    existing = set(session.query(Observation.icao24, Observation.time)
                   .filter(Observation.time >= oldest))
    added = 0
    for s in states:
        aircraft = known.get(s["icao24"])
        if aircraft is None:
            aircraft = Aircraft(icao24=s["icao24"], callsign=s["callsign"],
                                origin_country=s["origin_country"])
            session.add(aircraft)
            known[s["icao24"]] = aircraft
        elif s["callsign"]:
            aircraft.callsign = s["callsign"]
        if (s["icao24"], s["time"]) in existing:
            continue
        session.add(Observation(
            icao24=s["icao24"], time=s["time"], last_contact=s["last_contact"],
            lat=s["lat"], lon=s["lon"], altitude=s["altitude"], velocity=s["velocity"],
            heading=s["heading"], on_ground=s["on_ground"],
        ))
        existing.add((s["icao24"], s["time"]))
        added += 1
    return added


def collect_once(fetch=opensky_client.fetch_states):
    """Un cycle : récupération puis enregistrement."""
    states = fetch()
    with session_scope() as session:
        added = store(states, session)
    log.info("%d état(s) reçu(s), %d nouvelle(s) observation(s)", len(states), added)
    return added


def run():
    """Boucle infinie de collecte, avec gestion du quota et des erreurs réseau."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    init_db()
    if not (config.OPENSKY_CLIENT_ID and config.OPENSKY_CLIENT_SECRET):
        log.warning("Aucun identifiant OpenSky : accès anonyme (environ 400 crédits par jour).")
    while True:
        wait = config.COLLECT_INTERVAL_SECONDS
        try:
            collect_once()
        except opensky_client.RateLimited as e:
            wait = e.retry_after or 3600
            log.warning("Quota OpenSky épuisé, nouvelle tentative dans %d s", wait)
        except httpx.HTTPError as e:
            log.warning("Erreur OpenSky : %s", e)
        time.sleep(wait)
