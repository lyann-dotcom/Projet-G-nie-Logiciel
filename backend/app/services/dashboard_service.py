from __future__ import annotations

from datetime import timedelta

from sqlalchemy.orm import Session

from app.repositories import AircraftRepository, AlertRepository, RuleRepository
from app.schemas.alert import AlertOut
from app.schemas.dashboard import DashboardOut
from app.utils.time import utcnow

TRACKING_WINDOW = timedelta(minutes=15)


class DashboardService:
    def __init__(self, session: Session) -> None:
        self._aircraft = AircraftRepository(session)
        self._alerts = AlertRepository(session)
        self._rules = RuleRepository(session)

    def summary(self, recent_limit: int = 20) -> DashboardOut:
        rules = self._rules.list_all()
        return DashboardOut(
            aeronefs_suivis=self._aircraft.count_updated_since(utcnow() - TRACKING_WINDOW),
            aeronefs_total=self._aircraft.count_total(),
            alertes_actives=self._alerts.count_active(),
            regles_actives=sum(1 for r in rules if r.actif),
            regles_total=len(rules),
            alertes_par_regle=self._alerts.count_active_by_rule(),
            alertes_recentes=[
                AlertOut.model_validate(a) for a in self._alerts.list(limit=recent_limit)
            ],
        )
