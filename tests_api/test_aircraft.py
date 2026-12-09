API = "/api/v1"
ICAO = "3944ef"


def test_aircraft_requires_login(client):
    assert client.get(f"{API}/aircraft").status_code == 401


def test_aircraft_list(client, user_headers):
    response = client.get(f"{API}/aircraft", headers=user_headers)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"items", "total", "limit", "offset"}
    assert body["total"] == 2


def test_aircraft_search_by_callsign_is_case_insensitive(client, user_headers):
    response = client.get(f"{API}/aircraft?search=afr", headers=user_headers)
    items = response.json()["items"]
    assert [a["icao24"] for a in items] == [ICAO]


def test_aircraft_filter_by_country(client, user_headers):
    response = client.get(f"{API}/aircraft?country=ireland", headers=user_headers)
    assert [a["icao24"] for a in response.json()["items"]] == ["4ca7b4"]


def test_aircraft_detail(client, user_headers):
    response = client.get(f"{API}/aircraft/{ICAO.upper()}", headers=user_headers)
    assert response.status_code == 200
    assert response.json()["callsign"] == "AFR123"


def test_aircraft_unknown_returns_404(client, user_headers):
    response = client.get(f"{API}/aircraft/zzzzzz", headers=user_headers)
    assert response.status_code == 404
    assert "detail" in response.json()


def test_observations_default_order_is_most_recent_first(client, user_headers):
    response = client.get(f"{API}/aircraft/{ICAO}/observations", headers=user_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 10
    first = body["items"][0]
    assert {"time", "lat", "lon", "altitude", "velocity", "heading", "on_ground"} <= set(first)
    assert first["time"].endswith("Z")
    assert body["items"][0]["time"] > body["items"][-1]["time"]


def test_observations_order_asc(client, user_headers):
    response = client.get(
        f"{API}/aircraft/{ICAO}/observations?order=asc", headers=user_headers
    )
    items = response.json()["items"]
    assert items[0]["time"] < items[-1]["time"]


def test_observations_pagination(client, user_headers):
    response = client.get(
        f"{API}/aircraft/{ICAO}/observations?limit=3&offset=2", headers=user_headers
    )
    body = response.json()
    assert len(body["items"]) == 3
    assert body["total"] == 10
    assert body["limit"] == 3 and body["offset"] == 2


def test_observations_period_filters(client, user_headers):
    response = client.get(
        f"{API}/aircraft/{ICAO}/observations",
        params={"from": "2026-11-09T08:01:00Z"},
        headers=user_headers,
    )
    assert response.json()["total"] == 6
    response = client.get(
        f"{API}/aircraft/{ICAO}/observations",
        params={"to": "2026-11-09T08:00:30Z"},
        headers=user_headers,
    )
    assert response.json()["total"] == 3


def test_observations_limit_above_maximum_returns_422(client, user_headers):
    response = client.get(
        f"{API}/aircraft/{ICAO}/observations?limit=1001", headers=user_headers
    )
    assert response.status_code == 422


def test_trajectory_is_geojson_feature(client, user_headers):
    response = client.get(f"{API}/aircraft/{ICAO}/trajectory", headers=user_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["type"] == "Feature"
    assert body["geometry"]["type"] == "LineString"
    coordinates = body["geometry"]["coordinates"]
    # Ordre attendu : [longitude, latitude, altitude]
    assert coordinates[0] == [2.0, 48.5, 1000.0]
    properties = body["properties"]
    assert properties["point_count"] == len(coordinates) == 10
    assert len(properties["times"]) == 10
    assert len(properties["speeds"]) == 10
    assert len(properties["headings"]) == 10
    assert properties["start"].endswith("Z")


def test_trajectory_max_points_subsamples(client, user_headers):
    response = client.get(
        f"{API}/aircraft/{ICAO}/trajectory?max_points=5", headers=user_headers
    )
    assert response.status_code == 200
    assert response.json()["properties"]["point_count"] == 5


def test_trajectory_max_points_below_minimum_returns_422(client, user_headers):
    response = client.get(
        f"{API}/aircraft/{ICAO}/trajectory?max_points=1", headers=user_headers
    )
    assert response.status_code == 422


def test_trajectory_without_observations_is_empty(client, user_headers):
    response = client.get(f"{API}/aircraft/4ca7b4/trajectory", headers=user_headers)
    assert response.status_code == 200
    assert response.json()["properties"]["point_count"] == 0
    assert response.json()["geometry"]["coordinates"] == []


def test_stats_field_names_and_values(client, user_headers):
    response = client.get(f"{API}/aircraft/{ICAO}/stats", headers=user_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["observations"] == 10
    assert body["duration_min"] == 2.25
    assert body["altitude_min"] == 1000.0
    assert body["altitude_max"] == 1900.0
    assert body["velocity_mean"] == 204.5
    assert body["velocity_max"] == 209.0


def test_stats_without_observations_returns_null_values(client, user_headers):
    response = client.get(f"{API}/aircraft/4ca7b4/stats", headers=user_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["observations"] == 0
    assert body["altitude_max"] is None
    assert body["duration_min"] is None


def test_stats_unknown_aircraft_returns_404(client, user_headers):
    assert client.get(f"{API}/aircraft/zzzzzz/stats", headers=user_headers).status_code == 404
