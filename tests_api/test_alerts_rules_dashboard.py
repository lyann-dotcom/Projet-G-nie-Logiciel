API = "/api/v1"


# ---------- Alertes ----------

def test_alerts_require_login(client):
    assert client.get(f"{API}/alerts").status_code == 401


def test_alerts_sorted_most_recent_first(client, user_headers):
    response = client.get(f"{API}/alerts", headers=user_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    timestamps = [a["timestamp"] for a in body["items"]]
    assert timestamps == sorted(timestamps, reverse=True)
    assert timestamps[0].endswith("Z")
    first = body["items"][0]
    assert {"id", "icao24", "rule", "timestamp", "observed_value", "threshold",
            "criticality", "message"} <= set(first)


def test_alerts_order_asc(client, user_headers):
    response = client.get(f"{API}/alerts?order=asc", headers=user_headers)
    assert response.json()["items"][0]["id"] == 3


def test_alerts_filter_by_rule(client, user_headers):
    for rule in ("R3", "r3"):
        response = client.get(f"{API}/alerts?rule={rule}", headers=user_headers)
        assert response.status_code == 200
        items = response.json()["items"]
        assert len(items) == 2
        assert all(a["rule"] == "R3" for a in items)


def test_alerts_filter_by_icao24(client, user_headers):
    response = client.get(f"{API}/alerts?icao24=4CA7B4", headers=user_headers)
    assert response.json()["total"] == 2


def test_alerts_invalid_rule_returns_422(client, user_headers):
    assert client.get(f"{API}/alerts?rule=R9", headers=user_headers).status_code == 422


def test_alerts_pagination(client, user_headers):
    response = client.get(f"{API}/alerts?limit=2", headers=user_headers)
    body = response.json()
    assert len(body["items"]) == 2
    assert body["total"] == 3
    assert body["limit"] == 2


def test_alert_detail(client, user_headers):
    response = client.get(f"{API}/alerts/1", headers=user_headers)
    assert response.status_code == 200
    assert response.json()["criticality"] == "medium"


def test_alert_unknown_returns_404(client, user_headers):
    assert client.get(f"{API}/alerts/9999", headers=user_headers).status_code == 404


# ---------- Règles ----------

def test_rules_list_has_real_default_thresholds(client, user_headers):
    response = client.get(f"{API}/rules", headers=user_headers)
    assert response.status_code == 200
    rules = {r["id"]: r for r in response.json()}
    assert list(rules) == ["R1", "R2", "R3", "R4", "R5"]
    assert [rules[k]["threshold"] for k in rules] == [60.0, 30.0, 1000.0, 50.0, 45.0]
    assert set(rules["R1"]) == {"id", "description", "threshold", "unit"}


def test_rules_require_login(client):
    assert client.get(f"{API}/rules").status_code == 401


def test_rule_update_forbidden_for_utilisateur(client, user_headers):
    response = client.put(f"{API}/rules/R1", json={"threshold": 90}, headers=user_headers)
    assert response.status_code == 403


def test_rule_update_ok_for_superviseur_and_persisted(client, admin_headers):
    response = client.put(f"{API}/rules/R1", json={"threshold": 90}, headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["threshold"] == 90
    again = client.get(f"{API}/rules/R1", headers=admin_headers)
    assert again.json()["threshold"] == 90


def test_rule_update_invalid_threshold_returns_422(client, admin_headers):
    response = client.put(f"{API}/rules/R1", json={"threshold": 0}, headers=admin_headers)
    assert response.status_code == 422


def test_rule_update_empty_body_returns_422(client, admin_headers):
    assert client.put(f"{API}/rules/R1", json={}, headers=admin_headers).status_code == 422


def test_rule_unknown_returns_404(client, admin_headers):
    response = client.put(f"{API}/rules/R9", json={"threshold": 10}, headers=admin_headers)
    assert response.status_code == 404


# ---------- Dashboard ----------

def test_dashboard_requires_login(client):
    assert client.get(f"{API}/dashboard/summary").status_code == 401


def test_dashboard_forbidden_for_utilisateur(client, user_headers):
    for path in ("summary", "alerts-by-rule", "recent-alerts"):
        assert client.get(f"{API}/dashboard/{path}", headers=user_headers).status_code == 403


def test_dashboard_summary(client, admin_headers):
    response = client.get(f"{API}/dashboard/summary", headers=admin_headers)
    assert response.status_code == 200
    assert response.json() == {
        "aircraft_count": 2,
        "alerts_total": 3,
        "alerts_last_24h": 2,
        "rules_count": 5,
    }


def test_dashboard_alerts_by_rule(client, admin_headers):
    response = client.get(f"{API}/dashboard/alerts-by-rule", headers=admin_headers)
    assert response.status_code == 200
    counts = {r["rule"]: r["count"] for r in response.json()}
    assert counts == {"R1": 1, "R2": 0, "R3": 2, "R4": 0, "R5": 0}


def test_dashboard_recent_alerts(client, admin_headers):
    response = client.get(f"{API}/dashboard/recent-alerts?limit=2", headers=admin_headers)
    assert response.status_code == 200
    items = response.json()
    assert len(items) == 2
    assert items[0]["timestamp"] > items[1]["timestamp"]
