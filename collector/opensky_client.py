"""Client HTTP pour l'OpenSky Network : authentification OAuth2, appel /states/all, lecture
des vecteurs d'état.

Indices d'un vecteur d'état OpenSky : 0 icao24, 1 callsign, 2 origin_country,
3 time_position, 4 last_contact, 5 longitude, 6 latitude, 7 baro_altitude, 8 on_ground,
9 velocity, 10 true_track, 13 geo_altitude.
"""
import time
from datetime import datetime, timezone

import httpx

import config

_token = {"value": None, "expires_at": 0.0}


class RateLimited(Exception):
    """Quota journalier de crédits OpenSky épuisé (HTTP 429)."""

    def __init__(self, retry_after=None):
        super().__init__("quota OpenSky épuisé")
        self.retry_after = retry_after


def _get_token():
    """Jeton OAuth2 (valable environ 30 min, réutilisé jusqu'à expiration). None = anonyme."""
    if not (config.OPENSKY_CLIENT_ID and config.OPENSKY_CLIENT_SECRET):
        return None
    if _token["value"] and time.time() < _token["expires_at"] - 60:
        return _token["value"]
    r = httpx.post(config.OPENSKY_TOKEN_URL, timeout=15, data={
        "grant_type": "client_credentials",
        "client_id": config.OPENSKY_CLIENT_ID,
        "client_secret": config.OPENSKY_CLIENT_SECRET,
    })
    r.raise_for_status()
    data = r.json()
    _token["value"] = data["access_token"]
    _token["expires_at"] = time.time() + data.get("expires_in", 1800)
    return _token["value"]


def _to_utc(timestamp):
    if timestamp is None:
        return None
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).replace(tzinfo=None)


def parse_state(vector):
    """Transforme un vecteur d'état en dictionnaire ; None s'il n'a pas de position valide."""
    lon, lat, time_position = vector[5], vector[6], vector[3]
    if lat is None or lon is None or time_position is None:
        return None
    # Altitude : baro_altitude en priorité, repli sur geo_altitude, sinon None (consigne de A)
    altitude = vector[7]
    if altitude is None and len(vector) > 13:
        altitude = vector[13]
    return {
        "icao24": vector[0],
        "callsign": (vector[1] or "").strip() or None,
        "origin_country": vector[2],
        "time": _to_utc(time_position),
        "last_contact": _to_utc(vector[4]),
        "lat": lat,
        "lon": lon,
        "altitude": altitude,
        "on_ground": bool(vector[8]),
        "velocity": vector[9],
        "heading": vector[10],
    }


def fetch_states(bbox=None):
    """Récupère les aéronefs de la zone (par défaut config.OPENSKY_BBOX) avec position valide."""
    lamin, lomin, lamax, lomax = bbox or config.OPENSKY_BBOX
    headers = {}
    token = _get_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = httpx.get(f"{config.OPENSKY_API_URL}/states/all", headers=headers, timeout=30,
                  params={"lamin": lamin, "lomin": lomin, "lamax": lamax, "lomax": lomax})
    if r.status_code == 429:
        retry = r.headers.get("X-Rate-Limit-Retry-After-Seconds")
        raise RateLimited(int(retry) if retry and retry.isdigit() else None)
    r.raise_for_status()
    states = r.json().get("states") or []
    return [p for p in (parse_state(s) for s in states) if p]
