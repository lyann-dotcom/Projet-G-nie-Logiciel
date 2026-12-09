from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models import Alert
from app.repositories import AlertRepository


class AlertService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._alerts = AlertRepository(session)

    def list(
        self,
        acknowledged: bool | None = None,
        icao24: str | None = None,
        rule_code: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Alert]:
        return self._alerts.list(
            acknowledged=acknowledged,
            icao24=icao24,
            rule_code=rule_code,
            limit=limit,
            offset=offset,
        )

    def get(self, alert_id: int) -> Alert:
        alert = self._alerts.get(alert_id)
        if alert is None:
            raise NotFoundError(f"Alerte {alert_id} introuvable")
        return alert

    def acknowledge(self, alert_id: int) -> Alert:
        alert = self.get(alert_id)
        alert.acquittee = True
        self._session.commit()
        return alert
