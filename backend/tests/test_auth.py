from tests.conftest import PASSWORD, create_user

API = "/api/v1"


def test_health(client):
    response = client.get(f"{API}/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


def test_register_creates_utilisateur(client):
    response = client.post(
        f"{API}/auth/register",
        json={"email": "nouveau@aerosafe.fr", "password": PASSWORD},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "nouveau@aerosafe.fr"
    assert body["role"] == "utilisateur"
    assert "password" not in body
    assert "hashed_password" not in body


def test_register_duplicate_email_returns_409(client):
    payload = {"email": "double@aerosafe.fr", "password": PASSWORD}
    assert client.post(f"{API}/auth/register", json=payload).status_code == 201
    assert client.post(f"{API}/auth/register", json=payload).status_code == 409


def test_register_short_password_returns_422(client):
    response = client.post(
        f"{API}/auth/register",
        json={"email": "court@aerosafe.fr", "password": "abc"},
    )
    assert response.status_code == 422


def test_login_returns_token_and_user(client):
    create_user("login@aerosafe.fr")
    response = client.post(
        f"{API}/auth/login",
        json={"email": "login@aerosafe.fr", "password": PASSWORD},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 3600
    assert body["access_token"]
    assert body["user"]["email"] == "login@aerosafe.fr"
    assert body["user"]["role"] == "utilisateur"


def test_login_wrong_password_returns_401(client):
    create_user("faux@aerosafe.fr")
    response = client.post(
        f"{API}/auth/login",
        json={"email": "faux@aerosafe.fr", "password": "mauvaismdp123"},
    )
    assert response.status_code == 401
    assert "detail" in response.json()


def test_login_unknown_email_returns_401(client):
    response = client.post(
        f"{API}/auth/login",
        json={"email": "inconnu@aerosafe.fr", "password": PASSWORD},
    )
    assert response.status_code == 401


def test_swagger_token_route_accepts_form(client):
    create_user("form@aerosafe.fr")
    response = client.post(
        f"{API}/auth/token",
        data={"username": "form@aerosafe.fr", "password": PASSWORD},
    )
    assert response.status_code == 200
    assert response.json()["access_token"]


def test_me_without_token_returns_401(client):
    assert client.get(f"{API}/auth/me").status_code == 401


def test_me_with_invalid_token_returns_401(client):
    response = client.get(
        f"{API}/auth/me", headers={"Authorization": "Bearer jeton-invalide"}
    )
    assert response.status_code == 401


def test_me_with_token_returns_account(client, user_headers):
    response = client.get(f"{API}/auth/me", headers=user_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "user@aerosafe.fr"
