API = "/api/v1"
ICAO = "3944ef"


def test_aircraft_requires_login(client):
    assert client.get(f"{API}/aircraft").status_code == 401


def test_aircraft_list(client, user_headers):
    response = client.get(f"{API}/aircraft", headers=user_headers)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"items", "total", "limit", "offset"}
    assert body["total"] == 3


def test_aircraft_search_by_callsign(client, user_headers):
    response = client.get(f"{API}/aircraft?search=afr", headers=user_headers)
    items = response.json()["items"]
    assert len(items) == 1
    assert items[0]["icao24"] == ICAO


def test_aircraft_detail(client, user_headers):
    response = client.get(f"{API}/aircraft/{ICAO}", headers=user_headers)
    assert response.status_code == 200
    assert response.json()["icao24"] == ICAO


def test_aircraft_unknown_returns_404(client, user_headers):
    response = client.get(f"{API}/aircraft/zzzzzz", headers=user_headers)
    assert response.status_code == 404
    assert "detail" in response.json()


def test_observations_use_lat_lon_and_most_recent_first(client, user_headers):
    response = client.get(
        f"{API}/aircraft/{ICAO}/observations?limit=5", headers=user_headers
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 5
    first = body["items"][0]
    assert {"time", "lat", "lon", "altitude", "velocity", "heading", "on_ground"} <= set(first)
    assert "latitude" not in first
    assert body["items"][0]["time"] > body["items"][-1]["time"]


def test_observations_order_asc(client, user_headers):
    response = client.get(
        f"{API}/aircraft/{ICAO}/observations?limit=5&order=asc", headers=user_headers
    )
    items = response.json()["items"]
    assert items[0]["time"] < items[-1]["time"]


def test_observations_limit_above_maximum_returns_422(client, user_headers):
    response = client.get(
        f"{API}/aircraft/{ICAO}/observations?limit=5000", headers=user_headers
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
    assert coordinates[0] == [2.0, 48.5, 500.0]
    properties = body["properties"]
    assert properties["point_count"] == len(coordinates)
    assert len(properties["times"]) == len(coordinates)
    assert len(properties["speeds"]) == len(coordinates)
    assert len(properties["headings"]) == len(coordinates)


def test_trajectory_max_points_subsamples(client, user_headers):
    response = client.get(
        f"{API}/aircraft/{ICAO}/trajectory?max_points=10", headers=user_headers
    )
    assert response.status_code == 200
    assert response.json()["properties"]["point_count"] <= 10


def test_stats_field_names(client, user_headers):
    response = client.get(f"{API}/aircraft/{ICAO}/stats", headers=user_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["observations"] == 240
    assert body["duration_min"] == 59.75
    for field in ("altitude_max", "velocity_mean", "velocity_max"):
        assert body[field] is not None


def test_stats_unknown_aircraft_returns_404(client, user_headers):
    assert client.get(f"{API}/aircraft/zzzzzz/stats", headers=user_headers).status_code == 404
