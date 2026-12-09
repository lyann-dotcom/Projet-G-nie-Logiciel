"""Client de l'API REST OpenSky Network (https://openskynetwork.github.io/opensky-api/)."""

from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Any

import httpx

from app.core.config import Settings
from app.ingestion.models import StateVector
from app.ingestion.source import StateSource
from app.utils.time import from_epoch, utcnow

logger = logging.getLogger(__name__)


class RateLimitedError(Exception):
    def __init__(self, retry_after: int) -> None:
        super().__init__(f"OpenSky : limite de requêtes atteinte, réessayer dans {retry_after}s")
        self.retry_after = retry_after


class OpenSkyClient(StateSource):
    """Accès anonyme, ou authentifié (OAuth2 client credentials) si les identifiants sont fournis."""

    def __init__(self, settings: Settings, http: httpx.Client | None = None) -> None:
        self._settings = settings
        self._http = http or httpx.Client(timeout=20.0)
        self._token: str | None = None
        self._token_expires_at: float = 0.0

    # --- authentification -------------------------------------------------
    def _auth_headers(self) -> dict[str, str]:
        if not (self._settings.opensky_client_id and self._settings.opensky_client_secret):
            return {}
        if self._token is None or time.monotonic() >= self._token_expires_at:
            response = self._http.post(
                self._settings.opensky_auth_url,
                data={
                    "grant_type": "client_credentials",
                    "client_id": self._settings.opensky_client_id,
                    "client_secret": self._settings.opensky_client_secret,
                },
            )
            response.raise_for_status()
            data = response.json()
            self._token = data["access_token"]
            self._token_expires_at = time.monotonic() + max(int(data.get("expires_in", 300)) - 30, 0)
        return {"Authorization": f"Bearer {self._token}"}

    # --- StateSource ------------------------------------------------------
    def fetch(self) -> list[StateVector]:
        response = self._http.get(
            f"{self._settings.opensky_base_url}/states/all",
            params=self._settings.opensky_bbox_params,
            headers=self._auth_headers(),
        )
        if response.status_code == 429:
            retry = response.headers.get("X-Rate-Limit-Retry-After-Seconds", "60")
            raise RateLimitedError(int(retry) if retry.isdigit() else 60)
        response.raise_for_status()

        payload = response.json()
        api_time = from_epoch(payload.get("time")) or utcnow()
        vectors = [self.parse_state(raw, api_time) for raw in payload.get("states") or []]
        return [v for v in vectors if v is not None]

    def close(self) -> None:
        self._http.close()

    # --- parsing ----------------------------------------------------------
    @staticmethod
    def parse_state(raw: list[Any], api_time: datetime) -> StateVector | None:
        """Convertit un tableau OpenSky (indices documentés dans l'API) en ``StateVector``."""
        if not raw or len(raw) < 11 or not raw[0]:
            return None
        callsign = (raw[1] or "").strip() or None
        return StateVector(
            icao24=str(raw[0]).lower(),
            callsign=callsign,
            origin_country=raw[2],
            timestamp=api_time,
            time_position=from_epoch(raw[3]),
            last_contact=from_epoch(raw[4]),
            longitude=raw[5],
            latitude=raw[6],
            altitude=raw[7] if raw[7] is not None else (raw[13] if len(raw) > 13 else None),
            on_ground=bool(raw[8]),
            velocity=raw[9],
            heading=raw[10],
        )
