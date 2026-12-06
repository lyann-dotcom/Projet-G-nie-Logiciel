from tests.conftest import create_user

API = "/api/v1"


# ---------- Utilisateurs ----------

def test_users_list_forbidden_for_utilisateur(client, user_headers):
    assert client.get(f"{API}/users", headers=user_headers).status_code == 403


def test_users_list_requires_login(client):
    assert client.get(f"{API}/users").status_code == 401


def test_users_list_ok_for_superviseur(client, superviseur_headers):
    response = client.get(f"{API}/users", headers=superviseur_headers)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"items", "total", "limit", "offset"}
    assert body["total"] == 1


def test_superviseur_can_change_role(client, superviseur_headers):
    user_id = create_user("promu@aerosafe.fr")
    response = client.patch(
        f"{API}/users/{user_id}/role",
        json={"role": "superviseur"},
        headers=superviseur_headers,
    )
    assert response.status_code == 200
    assert response.json()["role"] == "superviseur"


def test_superviseur_cannot_change_own_role(client, superviseur_headers):
    me = client.get(f"{API}/auth/me", headers=superviseur_headers).json()
    response = client.patch(
        f"{API}/users/{me['id']}/role",
        json={"role": "utilisateur"},
        headers=superviseur_headers,
    )
    assert response.status_code == 400


def test_change_role_invalid_value_returns_422(client, superviseur_headers):
    user_id = create_user("invalide@aerosafe.fr")
    response = client.patch(
        f"{API}/users/{user_id}/role",
        json={"role": "admin"},
        headers=superviseur_headers,
    )
    assert response.status_code == 422


def test_utilisateur_cannot_change_role(client, user_headers):
    user_id = create_user("cible@aerosafe.fr")
    response = client.patch(
        f"{API}/users/{user_id}/role",
        json={"role": "superviseur"},
        headers=user_headers,
    )
    assert response.status_code == 403


def test_superviseur_can_delete_user(client, superviseur_headers):
    user_id = create_user("supprime@aerosafe.fr")
    response = client.delete(f"{API}/users/{user_id}", headers=superviseur_headers)
    assert response.status_code == 204
    assert client.get(f"{API}/users", headers=superviseur_headers).json()["total"] == 1


def test_delete_unknown_user_returns_404(client, superviseur_headers):
    response = client.delete(f"{API}/users/9999", headers=superviseur_headers)
    assert response.status_code == 404


# ---------- Règles ----------

def test_rules_list_for_utilisateur(client, user_headers):
    response = client.get(f"{API}/rules", headers=user_headers)
    assert response.status_code == 200
    assert [r["id"] for r in response.json()] == ["R1", "R2", "R3", "R4", "R5"]


def test_rule_update_forbidden_for_utilisateur(client, user_headers):
    response = client.put(
        f"{API}/rules/R1", json={"threshold": 600}, headers=user_headers
    )
    assert response.status_code == 403


def test_rule_update_ok_for_superviseur(client, superviseur_headers):
    response = client.put(
        f"{API}/rules/R1", json={"threshold": 600}, headers=superviseur_headers
    )
    assert response.status_code == 200
    assert response.json()["threshold"] == 600


def test_rule_update_invalid_threshold_returns_422(client, superviseur_headers):
    response = client.put(
        f"{API}/rules/R1", json={"threshold": 0}, headers=superviseur_headers
    )
    assert response.status_code == 422


def test_rule_update_empty_body_returns_422(client, superviseur_headers):
    response = client.put(f"{API}/rules/R1", json={}, headers=superviseur_headers)
    assert response.status_code == 422


def test_rule_unknown_returns_404(client, superviseur_headers):
    response = client.put(
        f"{API}/rules/R9", json={"threshold": 10}, headers=superviseur_headers
    )
    assert response.status_code == 404


# ---------- Alertes ----------

def test_alerts_sorted_most_recent_first(client, user_headers):
    response = client.get(f"{API}/alerts", headers=user_headers)
    assert response.status_code == 200
    timestamps = [a["timestamp"] for a in response.json()["items"]]
    assert timestamps == sorted(timestamps, reverse=True)


def test_alerts_filter_by_rule(client, user_headers):
    response = client.get(f"{API}/alerts?rule=R3", headers=user_headers)
    assert response.status_code == 200
    items = response.json()["items"]
    assert items
    assert all(a["rule"] == "R3" for a in items)


def test_alerts_invalid_rule_returns_422(client, user_headers):
    assert client.get(f"{API}/alerts?rule=R9", headers=user_headers).status_code == 422


def test_alerts_pagination(client, user_headers):
    response = client.get(f"{API}/alerts?limit=5&offset=0", headers=user_headers)
    body = response.json()
    assert len(body["items"]) == 5
    assert body["limit"] == 5
    assert body["total"] >= 5


def test_alert_status_forbidden_for_utilisateur(client, user_headers):
    response = client.patch(
        f"{API}/alerts/1/status", json={"status": "acquittee"}, headers=user_headers
    )
    assert response.status_code == 403


def test_alert_status_ok_for_superviseur(client, superviseur_headers):
    response = client.patch(
        f"{API}/alerts/1/status",
        json={"status": "resolue"},
        headers=superviseur_headers,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "resolue"


# ---------- Dashboard ----------

def test_dashboard_forbidden_for_utilisateur(client, user_headers):
    assert client.get(f"{API}/dashboard/summary", headers=user_headers).status_code == 403


def test_dashboard_requires_login(client):
    assert client.get(f"{API}/dashboard/summary").status_code == 401


def test_dashboard_summary_ok_for_superviseur(client, superviseur_headers):
    response = client.get(f"{API}/dashboard/summary", headers=superviseur_headers)
    assert response.status_code == 200
    assert set(response.json()) == {
        "aircraft_count",
        "alerts_total",
        "alerts_open",
        "rules_enabled",
    }


def test_dashboard_alerts_by_rule(client, superviseur_headers):
    response = client.get(f"{API}/dashboard/alerts-by-rule", headers=superviseur_headers)
    assert response.status_code == 200
    assert [r["rule"] for r in response.json()] == ["R1", "R2", "R3", "R4", "R5"]
