from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app import fake_alerts
from app.deps import get_current_user, require_superviseur
from app.models import User
from app.schemas_alerts import AlertListResponse, AlertOut, AlertStatusUpdate

router = APIRouter(prefix="/alerts", tags=["Alertes"])


def _as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _get_alert_or_404(alert_id: int) -> dict:
    alert = fake_alerts.get_alert(alert_id)
    if alert is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Alerte introuvable"
        )
    return alert


@router.get(
    "",
    response_model=AlertListResponse,
    summary="Lister les alertes",
    description="Triées de la plus récente à la plus ancienne par défaut "
    "(paramètre order). Filtres : rule (R1 à R5), icao24, from, to.",
)
def list_alerts(
    rule: str | None = Query(None, pattern="^[Rr][1-5]$", description="R1 à R5"),
    icao24: str | None = Query(None, description="Identifiant de l'aéronef"),
    from_: datetime | None = Query(None, alias="from", description="Début (ISO 8601 UTC)"),
    to: datetime | None = Query(None, description="Fin (ISO 8601 UTC)"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    order: Literal["asc", "desc"] = Query("desc"),
    _: User = Depends(get_current_user),
):
    items = fake_alerts.list_alerts(rule, icao24, _as_utc(from_), _as_utc(to), order)
    return AlertListResponse(
        items=items[offset : offset + limit],
        total=len(items),
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{alert_id}",
    response_model=AlertOut,
    summary="Détail d'une alerte",
)
def get_alert(alert_id: int, _: User = Depends(get_current_user)):
    return _get_alert_or_404(alert_id)


@router.patch(
    "/{alert_id}/status",
    response_model=AlertOut,
    summary="Changer le statut d'une alerte",
    description="Réservé au superviseur. Statuts : nouvelle, acquittee, resolue.",
)
def update_alert_status(
    alert_id: int,
    payload: AlertStatusUpdate,
    _: User = Depends(require_superviseur),
):
    alert = _get_alert_or_404(alert_id)
    alert["status"] = payload.status
    return alert
