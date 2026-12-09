API = "/api/v1"
PASSWORD = "motdepasse123"


def register(client, email="nouveau@aerosafe.fr", password=PASSWORD):
    return client.post(
        f"{API}/auth/register", json={"email": email, "password": password}
    )


# ---------- Santé ----------

def test_health_routes(client):
    for path in ("/health", f"{API}/health"):
        response = client.get(path)
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


# ---------- Inscription ----------

def test_register_creates_utilisateur(client):
    response = register(client)
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "nouveau@aerosafe.fr"
    assert body["role"] == "utilisateur"
    assert set(body) == {"id", "email", "role"}


def test_register_lowercases_email(client):
    response = register(client, email="Casse@Aerosafe.FR")
    assert response.status_code == 201
    assert response.json()["email"] == "casse@aerosafe.fr"


def test_register_duplicate_email_returns_409(client):
    assert register(client).status_code == 201
    response = register(client)
    assert response.status_code == 409
    assert "detail" in response.json()


def test_register_short_password_returns_422(client):
    assert register(client, password="abc").status_code == 422


def test_register_invalid_email_returns_422(client):
    assert register(client, email="pas-un-email").status_code == 422


# ---------- Connexion ----------

def test_login_returns_token_and_user(client):
    register(client)
    response = client.post(
        f"{API}/auth/login", json={"email": "nouveau@aerosafe.fr", "password": PASSWORD}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 3600
    assert body["access_token"]
    assert body["user"]["email"] == "nouveau@aerosafe.fr"
    assert body["user"]["role"] == "utilisateur"


def test_login_wrong_password_returns_401(client):
    response = client.post(
        f"{API}/auth/login",
        json={"email": "admin@aerosafe.test", "password": "mauvais-mot-de-passe"},
    )
    assert response.status_code == 401
    assert "detail" in response.json()


def test_login_unknown_email_returns_401(client):
    response = client.post(
        f"{API}/auth/login", json={"email": "inconnu@aerosafe.test", "password": "x"}
    )
    assert response.status_code == 401


def test_swagger_token_route_accepts_form(client):
    response = client.post(
        f"{API}/auth/token",
        data={"username": "admin@aerosafe.test", "password": "admin"},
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


def test_me_returns_account(client, user_headers):
    response = client.get(f"{API}/auth/me", headers=user_headers)
    assert response.status_code == 200
    assert response.json()["email"] == "user@aerosafe.test"
    assert response.json()["role"] == "utilisateur"


# ---------- Gestion des utilisateurs ----------

def test_users_list_requires_login(client):
    assert client.get(f"{API}/users").status_code == 401


def test_users_list_forbidden_for_utilisateur(client, user_headers):
    assert client.get(f"{API}/users", headers=user_headers).status_code == 403


def test_users_list_ok_for_superviseur(client, admin_headers):
    response = client.get(f"{API}/users", headers=admin_headers)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"items", "total", "limit", "offset"}
    assert body["total"] == 2
    assert set(body["items"][0]) == {"id", "email", "role"}


def test_superviseur_can_change_role(client, admin_headers):
    user_id = register(client).json()["id"]
    response = client.patch(
        f"{API}/users/{user_id}/role",
        json={"role": "superviseur"},
        headers=admin_headers,
    )
    assert response.status_code == 200
    assert response.json()["role"] == "superviseur"


def test_superviseur_cannot_change_own_role(client, admin_headers):
    me = client.get(f"{API}/auth/me", headers=admin_headers).json()
    response = client.patch(
        f"{API}/users/{me['id']}/role",
        json={"role": "utilisateur"},
        headers=admin_headers,
    )
    assert response.status_code == 400


def test_change_role_invalid_value_returns_422(client, admin_headers):
    user_id = register(client).json()["id"]
    response = client.patch(
        f"{API}/users/{user_id}/role", json={"role": "admin"}, headers=admin_headers
    )
    assert response.status_code == 422


def test_utilisateur_cannot_change_role(client, user_headers):
    me = client.get(f"{API}/auth/me", headers=user_headers).json()
    response = client.patch(
        f"{API}/users/{me['id']}/role",
        json={"role": "superviseur"},
        headers=user_headers,
    )
    assert response.status_code == 403


def test_superviseur_can_delete_user(client, admin_headers):
    user_id = register(client).json()["id"]
    assert client.delete(f"{API}/users/{user_id}", headers=admin_headers).status_code == 204
    assert client.get(f"{API}/users", headers=admin_headers).json()["total"] == 2


def test_delete_unknown_user_returns_404(client, admin_headers):
    assert client.delete(f"{API}/users/9999", headers=admin_headers).status_code == 404


def test_superviseur_cannot_delete_self(client, admin_headers):
    me = client.get(f"{API}/auth/me", headers=admin_headers).json()
    assert client.delete(f"{API}/users/{me['id']}", headers=admin_headers).status_code == 400
