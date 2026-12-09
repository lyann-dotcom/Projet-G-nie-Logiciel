from fastapi import APIRouter, Depends

from app.api.deps import get_dashboard_service, require_supervisor
from app.schemas.dashboard import DashboardOut
from app.services import DashboardService

router = APIRouter(
    prefix="/dashboard", tags=["Supervision"], dependencies=[Depends(require_supervisor)]
)


@router.get("", response_model=DashboardOut)
def dashboard(service: DashboardService = Depends(get_dashboard_service)) -> DashboardOut:
    return service.summary()
