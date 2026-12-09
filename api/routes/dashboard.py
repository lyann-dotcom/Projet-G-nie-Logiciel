from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.deps import get_db, require_superviseur, utcnow
from api.schemas import AlertOut, AlertsByRule, DashboardSummary
from database.models import Aircraft, Alert, Rule, User

router = APIRouter(prefix="/dashboard", tags=["Dashboard superviseur"])


@router.get(
    "/summary",
    response_model=DashboardSummary,
    summary="Résumé du dashboard",
    description="Réservé au superviseur : nombre d'aéronefs, d'alertes (total et sur les "
    "dernières 24 heures) et de règles.",
)
def summary(db: Session = Depends(get_db), _: User = Depends(require_superviseur)):
    since = utcnow() - timedelta(hours=24)
    return DashboardSummary(
        aircraft_count=db.scalar(select(func.count()).select_from(Aircraft)),
        alerts_total=db.scalar(select(func.count()).select_from(Alert)),
        alerts_last_24h=db.scalar(
            select(func.count()).select_from(Alert).where(Alert.timestamp >= since)
        ),
        rules_count=db.scalar(select(func.count()).select_from(Rule)),
    )


@router.get(
    "/alerts-by-rule",
    response_model=list[AlertsByRule],
    summary="Répartition des alertes par règle",
)
def alerts_by_rule(db: Session = Depends(get_db), _: User = Depends(require_superviseur)):
    counts = dict(db.execute(select(Alert.rule, func.count()).group_by(Alert.rule)).all())
    rules = db.scalars(select(Rule).order_by(Rule.id)).all()
    return [
        AlertsByRule(rule=r.id, description=r.description, count=counts.get(r.id, 0))
        for r in rules
    ]


@router.get(
    "/recent-alerts",
    response_model=list[AlertOut],
    summary="Alertes les plus récentes",
)
def recent_alerts(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    _: User = Depends(require_superviseur),
):
    return db.scalars(
        select(Alert).order_by(Alert.timestamp.desc(), Alert.id.desc()).limit(limit)
    ).all()
