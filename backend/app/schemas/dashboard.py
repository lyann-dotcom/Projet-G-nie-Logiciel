from __future__ import annotations

from pydantic import BaseModel

from app.schemas.alert import AlertOut


class DashboardOut(BaseModel):
    aeronefs_suivis: int  # vus dans les 15 dernières minutes
    aeronefs_total: int
    alertes_actives: int
    regles_actives: int
    regles_total: int
    alertes_par_regle: dict[str, int]
    alertes_recentes: list[AlertOut]
