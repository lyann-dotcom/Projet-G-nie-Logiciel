from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Aircraft


class AircraftRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, icao24: str) -> Aircraft | None:
        return self._session.get(Aircraft, icao24.lower())

    def upsert(
        self,
        icao24: str,
        callsign: str | None,
        country: str | None,
        last_update: datetime,
    ) -> Aircraft:
        aircraft = self.get(icao24)
        if aircraft is None:
            aircraft = Aircraft(icao24=icao24.lower())
            self._session.add(aircraft)
        if callsign:
            aircraft.callsign = callsign.strip()
        if country:
            aircraft.pays_origine = country
        aircraft.derniere_maj = last_update
        return aircraft

    def search(
        self,
        *,
        q: str | None = None,
        icao24: str | None = None,
        callsign: str | None = None,
        country: str | None = None,
        limit: int = 50,
    ) -> list[Aircraft]:
        """Filtrage multicritère (BF1) : OACI24, callsign, pays, ou recherche libre ``q``."""
        stmt = select(Aircraft)
        if q:
            term = f"%{q.strip()}%"
            stmt = stmt.where(
                or_(
                    Aircraft.icao24.ilike(term),
                    Aircraft.callsign.ilike(term),
                    Aircraft.pays_origine.ilike(term),
                )
            )
        if icao24:
            stmt = stmt.where(Aircraft.icao24.ilike(f"{icao24.strip()}%"))
        if callsign:
            stmt = stmt.where(Aircraft.callsign.ilike(f"%{callsign.strip()}%"))
        if country:
            stmt = stmt.where(Aircraft.pays_origine.ilike(f"%{country.strip()}%"))
        stmt = stmt.order_by(Aircraft.derniere_maj.desc(), Aircraft.icao24).limit(limit)
        return list(self._session.scalars(stmt))

    def count_total(self) -> int:
        return self._session.scalar(select(func.count()).select_from(Aircraft)) or 0

    def count_updated_since(self, since: datetime) -> int:
        stmt = select(func.count()).select_from(Aircraft).where(Aircraft.derniere_maj >= since)
        return self._session.scalar(stmt) or 0
