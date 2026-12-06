import os
import tempfile

# La base de test est définie AVANT d'importer l'application,
# pour ne jamais toucher à la vraie base PostgreSQL.
_tmp_dir = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_dir}/test.db"
os.environ["SECRET_KEY"] = "cle-secrete-de-test"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import ROLE_SUPERVISEUR, ROLE_UTILISATEUR, User  # noqa: E402
from app.security import hash_password  # noqa: E402

PASSWORD = "motdepasse123"


@pytest.fixture(autouse=True)
def reset_db():
    """Repart d'une base vide avant chaque test."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    return TestClient(app)


def create_user(email: str, role: str = ROLE_UTILISATEUR) -> int:
    with SessionLocal() as db:
        user = User(email=email, hashed_password=hash_password(PASSWORD), role=role)
        db.add(user)
        db.commit()
        db.refresh(user)
        return user.id


def auth_headers(client: TestClient, email: str) -> dict:
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": PASSWORD}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def user_headers(client):
    create_user("user@aerosafe.fr", ROLE_UTILISATEUR)
    return auth_headers(client, "user@aerosafe.fr")


@pytest.fixture
def superviseur_headers(client):
    create_user("chef@aerosafe.fr", ROLE_SUPERVISEUR)
    return auth_headers(client, "chef@aerosafe.fr")
