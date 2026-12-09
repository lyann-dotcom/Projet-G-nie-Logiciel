"""Tests d'intégration des routes FastAPI : authentification, RBAC et parcours BF1 à BF10."""

from __future__ import annotations

from datetime import timedelta

import pytest

from app.ingestion import ObservationProcessor, StateVector
from app.rules import RuleEngine
from app.utils.time import utcnow


def make_state(icao24: str, t, **overrides) -> StateVector:
    data = dict(
        icao24=icao24, callsign="AFR1234", origin_country="France", timestamp=t,
        time_position=t - timedelta(seconds=2), last_contact=t - timedelta(seconds=1),
        longitude=2.35, latitude=48.85, altitude=10000.0, on_ground=False,
        velocity=230.0, heading=90.0,
    )
    data.update(overrides)
    return StateVector(**data)


@pytest.fixture
def flight(client, database):
    """Un vol de 3 observations dont une provoque une alerte R3."""
    now = utcnow()
    with database.session_scope() as session:
        processor = ObservationProcessor(session, RuleEngine())
        processor.process_batch([make_state("394a01", now - timedelta(minutes=2))])
        processor.process_batch(
            [make_state("394a01", now - timedelta(minutes=1, seconds=50), altitude=10600.0,
                        latitude=48.86, longitude=2.36)]
        )
        processor.process_batch(
            [make_state("394a01", now - timedelta(minutes=1, seconds=35), altitude=10620.0,
                        latitude=48.87, longitude=2.37)]
        )
        processor.process_batch([make_state("4ca7b2", now, callsign="RYR88", origin_country="Irlande")])
    return "394a01"


# --- Authentification (BF9, BNF2) -----------------------------------------
def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_register_creates_utilisateur_and_login(client):
    r = client.post("/api/auth/register", json={"email": "new@aerosafe.dev", "password": "motdepasse1"})
    assert r.status_code == 201
    assert r.json()["role"] == "UTILISATEUR"
    assert "mot_de_passe_hash" not in r.json()
    login = client.post("/api/auth/login", data={"username": "new@aerosafe.dev", "password": "motdepasse1"})
    assert login.status_code == 200 and login.json()["role"] == "UTILISATEUR"


def test_register_duplicate_email_conflict(client, settings):
    r = client.post("/api/auth/register",
                    json={"email": settings.seed_user_email, "password": "motdepasse1"})
    assert r.status_code == 409


def test_register_rejects_short_password(client):
    r = client.post("/api/auth/register", json={"email": "a@aerosafe.dev", "password": "short"})
    assert r.status_code == 422


def test_login_wrong_password(client, settings):
    r = client.post("/api/auth/login",
                    data={"username": settings.seed_user_email, "password": "mauvais"})
    assert r.status_code == 401


def test_protected_route_requires_token(client):
    assert client.get("/api/aircraft").status_code == 401
    assert client.get("/api/aircraft", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_me(client, user_headers, settings):
    r = client.get("/api/auth/me", headers=user_headers)
    assert r.json()["email"] == settings.seed_user_email


# --- Séparation des droits (critère d'acceptation) ---------------------------
@pytest.mark.parametrize(
    ("method", "url"),
    [("get", "/api/dashboard"), ("get", "/api/alerts"), ("get", "/api/rules"),
     ("put", "/api/rules/R1"), ("post", "/api/alerts/1/acknowledge"),
     ("get", "/api/aircraft/394a01/anomaly-score")],
)
def test_utilisateur_cannot_access_supervisor_routes(client, user_headers, method, url):
    kwargs = {"json": {"actif": False}} if method == "put" else {}
    assert getattr(client, method)(url, headers=user_headers, **kwargs).status_code == 403


# --- Aéronefs (BF1 à BF5) -----------------------------------------------------
def test_search_by_all_criteria(client, user_headers, flight):
    h = user_headers
    assert len(client.get("/api/aircraft", headers=h).json()) == 2
    assert [a["icao24"] for a in client.get("/api/aircraft?icao24=394A", headers=h).json()] == ["394a01"]
    assert [a["icao24"] for a in client.get("/api/aircraft?callsign=ryr", headers=h).json()] == ["4ca7b2"]
    assert [a["icao24"] for a in client.get("/api/aircraft?country=franc", headers=h).json()] == ["394a01"]
    assert len(client.get("/api/aircraft?q=AFR", headers=h).json()) == 1


def test_aircraft_detail(client, user_headers, flight):
    r = client.get("/api/aircraft/394A01", headers=user_headers)
    body = r.json()
    assert r.status_code == 200
    assert body["statut"] == "EN_VOL"
    assert body["alertes_actives"] == 1
    assert body["derniere_observation"]["altitude"] == 10620.0


def test_aircraft_not_found(client, user_headers):
    assert client.get("/api/aircraft/ffffff", headers=user_headers).status_code == 404


def test_observations_are_chronological(client, user_headers, flight):
    obs = client.get(f"/api/aircraft/{flight}/observations?hours=1", headers=user_headers).json()
    assert len(obs) == 3
    times = [o["horodatage"] for o in obs]
    assert times == sorted(times)


def test_trajectory_contains_points_and_alert_marker(client, user_headers, flight):
    body = client.get(f"/api/aircraft/{flight}/trajectory?hours=1", headers=user_headers).json()
    assert len(body["points"]) == 3
    assert len(body["alertes"]) == 1
    marker = body["alertes"][0]
    assert marker["code_regle"] == "R3"
    assert (marker["latitude"], marker["longitude"]) == (48.86, 2.36)


def test_stats(client, user_headers, flight):
    body = client.get(f"/api/aircraft/{flight}/stats?hours=1", headers=user_headers).json()
    assert body["nb_observations"] == 3
    assert body["altitude_max"] == 10620.0
    assert body["distance_km"] > 0


def test_invalid_period_rejected(client, user_headers, flight):
    assert client.get(f"/api/aircraft/{flight}/stats?hours=0", headers=user_headers).status_code == 422


# --- Règles (BF6), alertes (BF7), dashboard (BF8) ---------------------------------
def test_list_and_update_rules(client, supervisor_headers):
    rules = client.get("/api/rules", headers=supervisor_headers).json()
    assert [r["code"] for r in rules] == ["R1", "R2", "R3", "R4", "R5"]
    r = client.put("/api/rules/r3", json={"seuil": 40, "actif": False}, headers=supervisor_headers)
    assert r.status_code == 200
    assert r.json()["seuil"] == 40 and r.json()["actif"] is False


def test_update_rule_validation(client, supervisor_headers):
    assert client.put("/api/rules/R3", json={"seuil": -1}, headers=supervisor_headers).status_code == 422
    assert client.put("/api/rules/R9", json={"seuil": 1}, headers=supervisor_headers).status_code == 404


def test_alert_listing_and_acknowledge(client, supervisor_headers, flight):
    alerts = client.get("/api/alerts?acknowledged=false", headers=supervisor_headers).json()
    assert len(alerts) == 1
    alert = alerts[0]
    assert alert["valeur_observee"] == pytest.approx(60.0)
    assert alert["seuil_applique"] == 25.0

    ack = client.post(f"/api/alerts/{alert['id']}/acknowledge", headers=supervisor_headers)
    assert ack.status_code == 200 and ack.json()["acquittee"] is True
    assert client.get("/api/alerts?acknowledged=false", headers=supervisor_headers).json() == []
    assert client.post("/api/alerts/9999/acknowledge", headers=supervisor_headers).status_code == 404


def test_dashboard(client, supervisor_headers, flight):
    body = client.get("/api/dashboard", headers=supervisor_headers).json()
    assert body["aeronefs_suivis"] == 2
    assert body["alertes_actives"] == 1
    assert body["regles_actives"] == 5 and body["regles_total"] == 5
    assert body["alertes_par_regle"] == {"R3": 1}
    assert len(body["alertes_recentes"]) == 1


def test_anomaly_score_endpoint_with_short_history(client, supervisor_headers, flight):
    body = client.get(f"/api/aircraft/{flight}/anomaly-score", headers=supervisor_headers).json()
    assert body["nb_points"] == 0  # historique trop court pour entraîner le modèle
    assert body["nb_alertes_regles"] == 1
