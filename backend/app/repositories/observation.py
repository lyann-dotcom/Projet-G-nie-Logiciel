from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Observation


class ObservationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, observation: Observation) -> Observation:
        self._session.add(observation)
        self._session.flush()
        return observation

    def latest(self, icao24: str) -> Observation | None:
        stmt = (
            select(Observation)
            .where(Observation.icao24 == icao24.lower())
            .order_by(Observation.horodatage.desc(), Observation.id.desc())
            .limit(1)
        )
        return self._session.scalars(stmt).first()

    def list_since(self, icao24: str, since: datetime, limit: int = 5000) -> list[Observation]:
        """Observations triées chronologiquement (ordre croissant)."""
        stmt = (
            select(Observation)
            .where(Observation.icao24 == icao24.lower(), Observation.horodatage >= since)
            .order_by(Observation.horodatage.desc(), Observation.id.desc())
            .limit(limit)
        )
        return list(reversed(list(self._session.scalars(stmt))))

    def purge_before(self, cutoff: datetime) -> int:
        result = self._session.execute(delete(Observation).where(Observation.horodatage < cutoff))
        return result.rowcount or 0
