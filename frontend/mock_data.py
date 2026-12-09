"""Données simulées pour développer le frontend sans backend.

`handle()` imite l'API réelle (mêmes chemins, mêmes filtres, même pagination
{items, total, limit, offset}, mêmes codes d'erreur). Tout ce fichier disparaîtra
quand l'API de C sera prête (AEROSAFE_USE_MOCK=0).
"""
import math
import re
from datetime import datetime, timedelta, timezone

T0 = datetime(2026, 11, 3, 10, 0, tzinfo=timezone.utc)
MAX_LIMIT = 200
OBSERVATIONS_MAX_LIMIT = 1000   # les observations ont une limite de page plus haute

# Les indicatifs OpenSky sont complétés par des espaces (8 caractères) et parfois absents
AIRCRAFT = [
    {"icao24": "3944ef", "callsign": "AFR1234 ", "origin_country": "France"},
    {"icao24": "4ca7b3", "callsign": "RYR88AB ", "origin_country": "Ireland"},
    {"icao24": "3c6444", "callsign": "DLH4KP  ", "origin_country": "Germany"},
    {"icao24": "4b1805", "callsign": None, "origin_country": "Switzerland"},
]

# icao24 -> (départ, arrivée, cap de base en degrés)
ROUTES = {
    "3944ef": ((49.00, 2.55), (43.63, 1.36), 188),
    "4ca7b3": ((53.42, -6.27), (49.00, 2.55), 135),
    # cap autour de 0° : permet de tester le passage 359° -> 1° dans les graphiques
    "3c6444": ((50.03, 8.57), (53.63, 9.99), 0),
}

ALERTS = [
    {"id": 1, "icao24": "3944ef", "rule": "R1", "timestamp": "2026-11-03T10:12:00Z",
     "observed_value": 95.0, "threshold": 60.0, "criticality": "medium", "status": "nouvelle",
     "message": "Délai depuis le dernier contact supérieur au seuil"},
    {"id": 2, "icao24": "3944ef", "rule": "R2", "timestamp": "2026-11-03T10:14:00Z",
     "observed_value": 48.0, "threshold": 30.0, "criticality": None, "status": "nouvelle",
     "message": "Position trop ancienne"},
    {"id": 3, "icao24": "4ca7b3", "rule": "R3", "timestamp": "2026-11-03T10:20:00Z",
     "observed_value": 1800.0, "threshold": 1000.0, "criticality": "high", "status": "acquittée",
     "message": "Variation d'altitude supérieure au seuil"},
    {"id": 4, "icao24": "4ca7b3", "rule": "R4", "timestamp": "2026-11-03T10:25:00Z",
     "observed_value": 72.0, "threshold": 50.0, "criticality": "medium", "status": "nouvelle",
     "message": "Variation de vitesse supérieure au seuil"},
    {"id": 5, "icao24": "3c6444", "rule": "R5", "timestamp": "2026-11-03T10:31:00Z",
     "observed_value": 80.0, "threshold": 45.0, "criticality": "high", "status": "nouvelle",
     "message": "Changement de direction supérieur au seuil"},
]

# Seuils provisoires : les vraies valeurs seront définies par B (spécification des règles).
RULES = [
    {"id": "R1", "name": "Contact perdu", "description": "Délai trop important depuis le dernier contact",
     "threshold": 60.0, "unit": "s", "active": True, "updated_at": "2026-11-03T09:00:00Z"},
    {"id": "R2", "name": "Position ancienne", "description": "Position devenue trop ancienne",
     "threshold": 30.0, "unit": "s", "active": True, "updated_at": "2026-11-03T09:00:00Z"},
    {"id": "R3", "name": "Variation d'altitude", "description": "Variation importante d'altitude",
     "threshold": 1000.0, "unit": "m", "active": True, "updated_at": "2026-11-03T09:00:00Z"},
    {"id": "R4", "name": "Variation de vitesse", "description": "Variation importante de vitesse",
     "threshold": 50.0, "unit": "m/s", "active": True, "updated_at": "2026-11-03T09:00:00Z"},
    {"id": "R5", "name": "Changement de direction", "description": "Changement important de direction",
     "threshold": 45.0, "unit": "°", "active": True, "updated_at": "2026-11-03T09:00:00Z"},
]


def get_observations(icao24):
    route = ROUTES.get(icao24)
    if route is None:
        return []
    start, end, base = route
    n = 60
    obs = []
    for i in range(n):
        f = i / (n - 1)
        climb = min(1.0, f / 0.3)
        obs.append({
            "time": (T0 + timedelta(minutes=i)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "lat": round(start[0] + (end[0] - start[0]) * f, 4),
            "lon": round(start[1] + (end[1] - start[1]) * f, 4),
            "altitude": round(10500 * climb, 1),
            "velocity": round(120 + 110 * climb + 2 * math.sin(i), 1),
            "heading": round((base + 4 * math.sin(i / 3)) % 360, 1),
            "on_ground": i < 2,
        })
    return obs


def paginate(items, limit, offset):
    return {"items": items[offset:offset + limit], "total": len(items),
            "limit": limit, "offset": offset}


def _between(items, key, date_from, date_to):
    """Filtre sur des dates ISO 8601 UTC (comparables comme du texte)."""
    return [i for i in items
            if (not date_from or i[key] >= date_from) and (not date_to or i[key] <= date_to)]


def _stats(icao24):
    obs = get_observations(icao24)
    if not obs:
        return {}
    alt = [o["altitude"] for o in obs if o["altitude"] is not None]
    vel = [o["velocity"] for o in obs if o["velocity"] is not None]
    return {
        "observations": len(obs),
        "altitude_max": max(alt) if alt else None,
        "velocity_mean": sum(vel) / len(vel) if vel else None,
        "velocity_max": max(vel) if vel else None,
        "duration_min": len(obs) - 1,
    }


def _paging(params, maximum=MAX_LIMIT):
    limit = max(1, min(int(params.get("limit", 50)), maximum))
    offset = max(0, int(params.get("offset", 0)))
    return limit, offset


def _downsample(items, max_points):
    """Réduit la liste à max_points éléments répartis régulièrement."""
    if len(items) <= max_points:
        return items
    step = (len(items) - 1) / (max_points - 1)
    return [items[round(i * step)] for i in range(max_points)]


def _trajectory(icao24, params):
    obs = _between(get_observations(icao24), "time", params.get("from"), params.get("to"))
    obs = _downsample(obs, max(2, min(int(params.get("max_points", 1000)), 5000)))
    return {
        "type": "Feature",
        "geometry": {"type": "LineString",
                     "coordinates": [[o["lon"], o["lat"], o["altitude"]] for o in obs]},
        "properties": {
            "icao24": icao24,
            "start": obs[0]["time"] if obs else None,
            "end": obs[-1]["time"] if obs else None,
            "point_count": len(obs),
            "times": [o["time"] for o in obs],
            "speeds": [o["velocity"] for o in obs],
            "headings": [o["heading"] for o in obs],
        },
    }


def handle(method, path, params=None, body=None, role=None):
    """Imite l'API. Renvoie (code HTTP, contenu JSON)."""
    params = params or {}

    if method == "GET" and path == "/aircraft":
        q = (params.get("query") or "").strip().lower()
        found = [a for a in AIRCRAFT
                 if q in a["icao24"] or q in (a["callsign"] or "").strip().lower()]
        return 200, paginate(found, *_paging(params))

    m = re.fullmatch(r"/aircraft/([0-9a-f]{6})(/observations|/stats|/trajectory)?", path)
    if method == "GET" and m:
        icao24, suffix = m.group(1), m.group(2)
        aircraft = next((a for a in AIRCRAFT if a["icao24"] == icao24), None)
        if aircraft is None:
            return 404, {"detail": "Aéronef introuvable"}
        if suffix is None:
            return 200, aircraft
        if suffix == "/stats":
            return 200, _stats(icao24)
        if suffix == "/trajectory":
            return 200, _trajectory(icao24, params)
        obs = _between(get_observations(icao24), "time", params.get("from"), params.get("to"))
        # tri comme l'API : desc par défaut (plus récentes d'abord), asc si order=asc
        obs = sorted(obs, key=lambda o: o["time"], reverse=params.get("order", "desc") != "asc")
        return 200, paginate(obs, *_paging(params, OBSERVATIONS_MAX_LIMIT))

    if method == "GET" and path == "/alerts":
        alerts = ALERTS
        if params.get("rule"):
            alerts = [a for a in alerts if a["rule"] == params["rule"]]
        if params.get("icao24"):
            alerts = [a for a in alerts if a["icao24"] == params["icao24"]]
        alerts = _between(alerts, "timestamp", params.get("from"), params.get("to"))
        alerts = sorted(alerts, key=lambda a: a["timestamp"], reverse=True)
        return 200, paginate(alerts, *_paging(params))

    if method == "GET" and path == "/rules":
        return 200, RULES

    m = re.fullmatch(r"/rules/(R[1-5])", path)
    if method == "PUT" and m:
        if role != "superviseur":
            return 403, {"detail": "Réservé au superviseur"}
        body = body or {}
        if "threshold" in body and not float(body["threshold"]) > 0:
            return 422, {"detail": "Le seuil doit être strictement positif"}
        for r in RULES:
            if r["id"] == m.group(1):
                if "threshold" in body:
                    r["threshold"] = float(body["threshold"])
                if "active" in body:
                    r["active"] = bool(body["active"])
                r["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                return 200, r

    return 404, {"detail": "Route inconnue"}
