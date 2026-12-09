from fastapi import APIRouter, Depends, Query

from app.api.deps import get_alert_service, require_supervisor
from app.models import Alert
from app.schemas.alert import AlertOut
from app.services import AlertService

router = APIRouter(
    prefix="/alerts", tags=["Alertes"], dependencies=[Depends(require_supervisor)]
)


@router.get("", response_model=list[AlertOut])
def list_alerts(
    acknowledged: bool | None = Query(default=None, description="Filtrer sur l'acquittement"),
    icao24: str | None = None,
    rule_code: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    service: AlertService = Depends(get_alert_service),
) -> list[Alert]:
    return service.list(acknowledged, icao24, rule_code, limit, offset)


@router.get("/{alert_id}", response_model=AlertOut)
def get_alert(alert_id: int, service: AlertService = Depends(get_alert_service)) -> Alert:
    return service.get(alert_id)


@router.post("/{alert_id}/acknowledge", response_model=AlertOut)
def acknowledge_alert(
    alert_id: int, service: AlertService = Depends(get_alert_service)
) -> Alert:
    return service.acknowledge(alert_id)
