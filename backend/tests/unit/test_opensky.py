from __future__ import annotations

from datetime import UTC, datetime

import httpx
import pytest

from app.core.config import Settings
from app.ingestion import OpenSkyClient, RateLimitedError

API_TIME = datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC)

RAW = [
    "394A01", "AFR1234 ", "France", 1764590395, 1764590398, 2.35, 48.85,
    10668.0, False, 233.3, 112.0, 0.0, None, 10700.0, "1000", False, 0, 0,
]


def test_parse_state_vector():
    sv = OpenSkyClient.parse_state(RAW, API_TIME)
    assert sv is not None
    assert sv.icao24 == "394a01"
    assert sv.callsign == "AFR1234"
    assert sv.origin_country == "France"
    assert sv.altitude == 10668.0
    assert sv.velocity == 233.3
    assert sv.heading == 112.0
    assert sv.timestamp == API_TIME
    assert sv.last_contact.tzinfo is not None


def test_parse_falls_back_to_geometric_altitude():
    raw = list(RAW)
    raw[7] = None
    assert OpenSkyClient.parse_state(raw, API_TIME).altitude == 10700.0


def test_parse_invalid_returns_none():
    assert OpenSkyClient.parse_state([], API_TIME) is None
    assert OpenSkyClient.parse_state(["", None], API_TIME) is None


def _client(handler) -> OpenSkyClient:
    return OpenSkyClient(
        Settings(database_url="sqlite://"), http=httpx.Client(transport=httpx.MockTransport(handler))
    )


def test_fetch_parses_payload_and_sends_bbox():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["params"] = dict(request.url.params)
        return httpx.Response(200, json={"time": 1764590400, "states": [RAW, None or []]})

    vectors = _client(handler).fetch()
    assert len(vectors) == 1
    assert "lamin" in seen["params"]


def test_fetch_handles_empty_states():
    client = _client(lambda r: httpx.Response(200, json={"time": 1764590400, "states": None}))
    assert client.fetch() == []


def test_fetch_rate_limited():
    client = _client(
        lambda r: httpx.Response(429, headers={"X-Rate-Limit-Retry-After-Seconds": "42"})
    )
    with pytest.raises(RateLimitedError) as exc:
        client.fetch()
    assert exc.value.retry_after == 42
