from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.deps import get_current_user, get_db, to_naive_utc
from api.schemas import AlertOut, Page
from database.models import Alert, User

router = APIRouter(prefix="/alerts", tags=["Alertes"])


@router.get(
    "",
    response_model=Page[AlertOut],
    summary="Lister les alertes",
    description="Triées de la plus récente à la plus ancienne par défaut (paramètre order). "
    "Filtres : rule (R1 à R5), icao24, from, to.",
)
def list_alerts(
    rule: str | None = Query(None, pattern="^[Rr][1-5]$", description="R1 à R5"),
    icao24: str | None = Query(None, description="Identifiant de l'aéronef"),
    from_: datetime | None = Query(None, alias="from", description="Début (ISO 8601 UTC)"),
    to: datetime | None = Query(None, description="Fin (ISO 8601 UTC)"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    order: Literal["asc", "desc"] = Query("desc"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = select(Alert)
    if rule:
        query = query.where(Alert.rule == rule.upper())
    if icao24:
        query = query.where(Alert.icao24 == icao24.strip().lower())
    start, end = to_naive_utc(from_), to_naive_utc(to)
    if start is not None:
        query = query.where(Alert.timestamp >= start)
    if end is not None:
        query = query.where(Alert.timestamp <= end)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    ordering = Alert.timestamp.desc() if order == "desc" else Alert.timestamp.asc()
    items = db.scalars(query.order_by(ordering, Alert.id.desc()).offset(offset).limit(limit)).all()
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/{alert_id}", response_model=AlertOut, summary="Détail d'une alerte")
def get_alert(
    alert_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)
):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Alerte introuvable"
        )
    return alert
