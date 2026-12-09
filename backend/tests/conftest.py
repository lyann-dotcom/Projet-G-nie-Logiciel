from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.core.database import Database
from app.main import create_app

T0 = datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC)


@pytest.fixture
def settings() -> Settings:
    return Settings(
        database_url="sqlite://",
        jwt_secret="test-secret-with-at-least-32-bytes-long",
        bcrypt_rounds=4,
        auto_create_tables=True,
    )


@pytest.fixture
def database(settings: Settings) -> Database:
    return Database(
        settings.database_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


@pytest.fixture
def client(settings: Settings, database: Database) -> Iterator[TestClient]:
    app = create_app(settings, database)
    with TestClient(app) as test_client:
        yield test_client


def login(client: TestClient, email: str, password: str) -> dict[str, str]:
    response = client.post("/api/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def supervisor_headers(client: TestClient, settings: Settings) -> dict[str, str]:
    return login(client, settings.seed_supervisor_email, settings.seed_supervisor_password)


@pytest.fixture
def user_headers(client: TestClient, settings: Settings) -> dict[str, str]:
    return login(client, settings.seed_user_email, settings.seed_user_password)
