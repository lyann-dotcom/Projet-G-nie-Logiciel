from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Alert


class AlertRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, alert: Alert) -> Alert:
        self._session.add(alert)
        self._session.flush()
        return alert

    def get(self, alert_id: int) -> Alert | None:
        return self._session.get(Alert, alert_id)

    def list(
        self,
        *,
        acknowledged: bool | None = None,
        icao24: str | None = None,
        rule_code: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Alert]:
        stmt = select(Alert)
        if acknowledged is not None:
            stmt = stmt.where(Alert.acquittee.is_(acknowledged))
        if icao24:
            stmt = stmt.where(Alert.icao24 == icao24.lower())
        if rule_code:
            stmt = stmt.where(Alert.code_regle == rule_code.upper())
        stmt = stmt.order_by(Alert.horodatage.desc(), Alert.id.desc()).limit(limit).offset(offset)
        return list(self._session.scalars(stmt))

    def list_for_aircraft_since(self, icao24: str, since: datetime) -> list[Alert]:
        stmt = (
            select(Alert)
            .where(Alert.icao24 == icao24.lower(), Alert.horodatage >= since)
            .order_by(Alert.horodatage)
        )
        return list(self._session.scalars(stmt))

    def exists_recent(self, icao24: str, rule_code: str, since: datetime) -> bool:
        stmt = (
            select(Alert.id)
            .where(
                Alert.icao24 == icao24.lower(),
                Alert.code_regle == rule_code,
                Alert.horodatage >= since,
            )
            .limit(1)
        )
        return self._session.scalars(stmt).first() is not None

    def count_active(self, icao24: str | None = None) -> int:
        stmt = select(func.count()).select_from(Alert).where(Alert.acquittee.is_(False))
        if icao24:
            stmt = stmt.where(Alert.icao24 == icao24.lower())
        return self._session.scalar(stmt) or 0

    def count_active_by_rule(self) -> dict[str, int]:
        stmt = (
            select(Alert.code_regle, func.count())
            .where(Alert.acquittee.is_(False))
            .group_by(Alert.code_regle)
        )
        return {code: count for code, count in self._session.execute(stmt)}
