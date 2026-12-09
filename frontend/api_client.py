"""Seul point d'entrée vers les données.

Tant que AEROSAFE_USE_MOCK=1 (valeur par défaut), les réponses viennent de mock_data.py,
qui imite l'API réelle. Quand l'API FastAPI est prête :
    AEROSAFE_USE_MOCK=0 AEROSAFE_API_URL=http://localhost:8000
Les pages n'importent jamais mock_data ni httpx directement.
"""
import os
import re
import time

import httpx
import streamlit as st
from streamlit.errors import StreamlitPageNotFoundError

import mock_data

API_URL = os.getenv("AEROSAFE_API_URL", "http://localhost:8000")
API_PREFIX = "/api/v1"
USE_MOCK = os.getenv("AEROSAFE_USE_MOCK", "1") == "1"

ALERTS_PAGE_SIZE = 200        # limite maximale par page pour la plupart des listes
OBS_PAGE_SIZE = 1000          # limite maximale par page pour les observations
MAX_PAGES = 25                # garde-fou : jamais plus de 25 pages par chargement groupé
ICAO24_RE = re.compile(r"^[0-9a-f]{6}$")

# Comptes de démonstration (mode simulé uniquement)
MOCK_USERS = {
    "user@aerosafe.test": {"password": "user", "role": "utilisateur", "id": 1},
    "admin@aerosafe.test": {"password": "admin", "role": "superviseur", "id": 2},
}


# --------------------------------------------------------------------- outils

def normalize_icao24(text):
    """Renvoie l'ICAO24 en minuscules s'il est valide (6 caractères hexadécimaux), sinon None."""
    value = (text or "").strip().lower()
    return value if ICAO24_RE.match(value) else None


def redirect_to_login(message):
    """Vide la session et renvoie vers la page de connexion avec un message."""
    st.session_state.clear()
    st.session_state["flash"] = message
    try:
        st.switch_page("app.py")
    except StreamlitPageNotFoundError:  # page lancée seule (tests) : on affiche juste le message
        st.session_state.pop("flash", None)
        st.warning(message)
        st.stop()


def _detail(payload):
    """Message d'erreur de l'API : {"detail": "texte"} ou, pour une erreur de validation, une liste."""
    if isinstance(payload, dict) and "detail" in payload:
        detail = payload["detail"]
        if isinstance(detail, list):
            return "; ".join(str(d.get("msg", d)) if isinstance(d, dict) else str(d) for d in detail)
        return str(detail)
    return "erreur inconnue"


def _request(method, path, **kwargs):
    """Appelle l'API (ou le mock) et gère les erreurs communes : 401, 403, autres, API injoignable."""
    if USE_MOCK:
        status, payload = mock_data.handle(
            method, path, params=kwargs.get("params"), body=kwargs.get("json"),
            role=st.session_state.get("role"),
        )
    else:
        headers = {}
        token = st.session_state.get("token")
        if token:
            headers["Authorization"] = f"Bearer {token}"
        try:
            r = httpx.request(method, f"{API_URL}{API_PREFIX}{path}",
                              headers=headers, timeout=10, **kwargs)
        except httpx.RequestError:
            st.error(f"Impossible de joindre l'API ({API_URL}). Vérifie qu'elle est lancée.")
            st.stop()
        status = r.status_code
        try:
            payload = r.json()
        except ValueError:
            payload = {"detail": r.text}

    if status == 401:
        redirect_to_login("Session expirée ou non connectée. Reconnecte-toi.")
    if status == 403:
        st.error(f"Accès refusé : {_detail(payload)}")
        st.stop()
    if status >= 400:
        st.error(f"Erreur API ({status}) : {_detail(payload)}")
        st.stop()
    return payload


def _items(payload):
    """L'API renvoie {items, total, limit, offset} ; on accepte aussi une simple liste."""
    if isinstance(payload, dict) and "items" in payload:
        return payload["items"]
    return payload


def _page(payload):
    """Normalise une réponse de liste en {items, total, limit, offset}."""
    if isinstance(payload, dict) and "items" in payload:
        return payload
    return {"items": payload, "total": len(payload), "limit": len(payload), "offset": 0}


def _get_all(path, params=None, page_size=ALERTS_PAGE_SIZE):
    """Parcourt toutes les pages et renvoie la liste complète."""
    items, offset = [], 0
    for _ in range(MAX_PAGES):
        payload = _request("GET", path, params={**(params or {}), "limit": page_size, "offset": offset})
        items.extend(_items(payload))
        total = payload.get("total") if isinstance(payload, dict) else None
        offset += page_size
        if total is None or offset >= total:
            return items
    st.warning(f"Données tronquées à {len(items)} lignes (garde-fou de {MAX_PAGES} pages).")
    return items


def _clean_aircraft(a):
    """OpenSky complète les indicatifs avec des espaces et peut ne pas en fournir."""
    a = dict(a)
    if isinstance(a.get("callsign"), str):
        a["callsign"] = a["callsign"].strip() or None
    return a


# ------------------------------------------------------------------ connexion

def login(email, password):
    """Renvoie {"token", "role", "email", "expires_at"} ou None si les identifiants sont faux."""
    email = email.strip().lower()
    if USE_MOCK:
        user = MOCK_USERS.get(email)
        if user and user["password"] == password:
            return {"token": f"mock-{user['id']}", "role": user["role"],
                    "email": email, "expires_at": time.time() + 3600}
        return None
    try:
        r = httpx.post(f"{API_URL}{API_PREFIX}/auth/login",
                       json={"email": email, "password": password}, timeout=10)
    except httpx.RequestError:
        st.error(f"Impossible de joindre l'API ({API_URL}).")
        return None
    if r.status_code in (400, 401):
        return None
    if r.status_code != 200:
        st.error(f"Erreur API ({r.status_code}) : {_detail(r.json() if r.content else None)}")
        return None
    data = r.json()
    return {"token": data["access_token"], "role": data["user"]["role"],
            "email": data["user"]["email"],
            "expires_at": time.time() + data.get("expires_in", 3600)}


# ------------------------------------------------------------------- données

def search_aircraft(query):
    payload = _request("GET", "/aircraft", params={"query": query, "limit": 50})
    return [_clean_aircraft(a) for a in _items(payload)]


def get_aircraft(icao24):
    return _clean_aircraft(_request("GET", f"/aircraft/{icao24}"))


def get_trajectory(icao24, date_from=None, date_to=None, max_points=5000):
    """Trajectoire complète en une seule requête (GeoJSON, sans pagination, 5000 points au plus).

    Renvoie une liste de points chronologiques {time, lat, lon, altitude, velocity, heading}.
    """
    params = {k: v for k, v in {"from": date_from, "to": date_to, "max_points": max_points}.items() if v}
    feature = _request("GET", f"/aircraft/{icao24}/trajectory", params=params)
    coords = ((feature.get("geometry") or {}).get("coordinates")) or []
    props = feature.get("properties") or {}
    times = props.get("times") or [None] * len(coords)
    speeds = props.get("speeds") or [None] * len(coords)
    headings = props.get("headings") or [None] * len(coords)
    return [
        {"time": t, "lon": c[0], "lat": c[1], "altitude": c[2] if len(c) > 2 else None,
         "velocity": v, "heading": h}
        for c, t, v, h in zip(coords, times, speeds, headings)
    ]


def get_observations(icao24, date_from=None, date_to=None):
    """Observations brutes (liste paginée), de la plus ancienne à la plus récente."""
    params = {k: v for k, v in {"from": date_from, "to": date_to, "order": "asc"}.items() if v}
    return _get_all(f"/aircraft/{icao24}/observations", params, page_size=OBS_PAGE_SIZE)


def get_stats(icao24):
    return _request("GET", f"/aircraft/{icao24}/stats")


def get_alerts(rule=None, icao24=None, date_from=None, date_to=None, limit=50, offset=0):
    """Une page d'alertes : {"items": [...], "total": n, "limit": l, "offset": o}."""
    params = {k: v for k, v in {"rule": rule, "icao24": icao24,
                                "from": date_from, "to": date_to}.items() if v}
    return _page(_request("GET", "/alerts", params={**params, "limit": limit, "offset": offset}))


def get_rules():
    return _items(_request("GET", "/rules"))


def update_rule(rule_id, threshold=None, active=None):
    """Modifie le seuil et/ou l'état actif d'une règle (superviseur). Les deux champs sont facultatifs."""
    body = {k: v for k, v in {"threshold": threshold, "active": active}.items() if v is not None}
    _request("PUT", f"/rules/{rule_id}", json=body)
    return True
