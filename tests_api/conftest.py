import os
import tempfile

# Base de test : fichier SQLite temporaire, définie AVANT d'importer le projet,
# pour ne jamais toucher à la vraie base.
_tmp_dir = tempfile.mkdtemp()
os.environ["AEROSAFE_DATABASE_URL"] = f"sqlite:///{_tmp_dir}/test.db"

from datetime import datetime, timedelta  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from api.app import app  # noqa: E402
from api.deps import utcnow  # noqa: E402
from api.security import seed_demo_users  # noqa: E402
from database.models import Aircraft, Alert, Base, Observation  # noqa: E402
from database.session import engine, init_db, session_scope  # noqa: E402

BASE_TIME = datetime(2026, 11, 9, 8, 0, 0)  # UTC, sans fuseau comme dans la base


@pytest.fixture(autouse=True)
def reset_db():
    """Repart d'une base propre avant chaque test : règles par défaut, comptes de
    démonstration, 2 aéronefs, 10 observations et 3 alertes."""
    Base.metadata.drop_all(engine)
    init_db()
    now = utcnow()
    with session_scope() as session:
        seed_demo_users(session)
        session.add_all(
            [
                Aircraft(icao24="3944ef", callsign="AFR123", origin_country="France"),
                Aircraft(icao24="4ca7b4", callsign="RYR456", origin_country="Ireland"),
            ]
        )
        session.flush()
        for i in range(10):
            t = BASE_TIME + timedelta(seconds=15 * i)
            session.add(
                Observation(
                    icao24="3944ef",
                    time=t,
                    last_contact=t,
                    lat=round(48.5 + i * 0.01, 5),
                    lon=round(2.0 + i * 0.01, 5),
                    altitude=1000.0 + i * 100,
                    velocity=200.0 + i,
                    heading=60.0 + i,
                    on_ground=False,
                )
            )
        session.add_all(
            [
                Alert(icao24="4ca7b4", rule="R1", timestamp=now - timedelta(hours=1),
                      observed_value=95.0, threshold=60.0, criticality="medium",
                      message="Aucun contact depuis 95 s"),
                Alert(icao24="3944ef", rule="R3", timestamp=now - timedelta(hours=2),
                      observed_value=1800.0, threshold=1000.0, criticality="high",
                      message="Variation d'altitude de 1800 m"),
                Alert(icao24="4ca7b4", rule="R3", timestamp=now - timedelta(hours=72),
                      observed_value=1200.0, threshold=1000.0, criticality="low",
                      message="Variation d'altitude de 1200 m"),
            ]
        )
    yield


@pytest.fixture
def client():
    return TestClient(app)


def _login(client, email, password):
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def admin_headers(client):
    return _login(client, "admin@aerosafe.test", "admin")


@pytest.fixture
def user_headers(client):
    return _login(client, "user@aerosafe.test", "user")
