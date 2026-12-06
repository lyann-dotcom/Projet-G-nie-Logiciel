from fastapi import APIRouter, Depends, Query

from app import fake_alerts, fake_data
from app.deps import require_superviseur
from app.models import User
from app.schemas_alerts import AlertOut, AlertsByRule, DashboardSummary

router = APIRouter(prefix="/dashboard", tags=["Dashboard superviseur"])


@router.get(
    "/summary",
    response_model=DashboardSummary,
    summary="Résumé du dashboard",
    description="Réservé au superviseur : nombre d'aéronefs, d'alertes "
    "(total et nouvelles) et de règles actives.",
)
def summary(_: User = Depends(require_superviseur)):
    alerts = fake_alerts.ALERTS
    return DashboardSummary(
        aircraft_count=len(fake_data.AIRCRAFT),
        alerts_total=len(alerts),
        alerts_open=sum(1 for a in alerts if a["status"] == "nouvelle"),
        rules_enabled=sum(1 for r in fake_alerts.RULES if r["enabled"]),
    )


@router.get(
    "/alerts-by-rule",
    response_model=list[AlertsByRule],
    summary="Répartition des alertes par règle",
)
def alerts_by_rule(_: User = Depends(require_superviseur)):
    return [
        AlertsByRule(
            rule=r["id"],
            name=r["name"],
            count=sum(1 for a in fake_alerts.ALERTS if a["rule"] == r["id"]),
        )
        for r in fake_alerts.RULES
    ]


@router.get(
    "/recent-alerts",
    response_model=list[AlertOut],
    summary="Alertes les plus récentes",
)
def recent_alerts(
    limit: int = Query(10, ge=1, le=50),
    _: User = Depends(require_superviseur),
):
    return fake_alerts.list_alerts(order="desc")[:limit]
