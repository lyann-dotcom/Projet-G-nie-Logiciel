from fastapi import APIRouter, Depends, Query

from app.api.deps import (
    get_aircraft_service,
    get_anomaly_service,
    get_current_user,
    require_supervisor,
)
from app.models import Aircraft, Observation
from app.schemas.aircraft import (
    AircraftDetail,
    AircraftOut,
    FlightStats,
    ObservationOut,
    TrajectoryOut,
)
from app.schemas.anomaly import AnomalyReport
from app.services import AircraftService, AnomalyService

router = APIRouter(
    prefix="/aircraft", tags=["Aéronefs"], dependencies=[Depends(get_current_user)]
)

Hours = Query(default=6, ge=1, le=168, description="Fenêtre d'analyse en heures (1, 6, 24…)")


@router.get("", response_model=list[AircraftOut])
def search_aircraft(
    q: str | None = Query(default=None, description="Recherche libre (OACI24, callsign, pays)"),
    icao24: str | None = None,
    callsign: str | None = None,
    country: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    service: AircraftService = Depends(get_aircraft_service),
) -> list[Aircraft]:
    return service.search(q=q, icao24=icao24, callsign=callsign, country=country, limit=limit)


@router.get("/{icao24}", response_model=AircraftDetail)
def aircraft_detail(
    icao24: str, service: AircraftService = Depends(get_aircraft_service)
) -> AircraftDetail:
    return service.get_detail(icao24)


@router.get("/{icao24}/observations", response_model=list[ObservationOut])
def aircraft_observations(
    icao24: str,
    hours: int = Hours,
    service: AircraftService = Depends(get_aircraft_service),
) -> list[Observation]:
    return service.observations(icao24, hours)


@router.get("/{icao24}/trajectory", response_model=TrajectoryOut)
def aircraft_trajectory(
    icao24: str,
    hours: int = Hours,
    service: AircraftService = Depends(get_aircraft_service),
) -> TrajectoryOut:
    return service.trajectory(icao24, hours)


@router.get("/{icao24}/stats", response_model=FlightStats)
def aircraft_stats(
    icao24: str,
    hours: int = Hours,
    service: AircraftService = Depends(get_aircraft_service),
) -> FlightStats:
    return service.stats(icao24, hours)


@router.get(
    "/{icao24}/anomaly-score",
    response_model=AnomalyReport,
    dependencies=[Depends(require_supervisor)],
    summary="(Optionnel) Score d'anomalie IA — Superviseur",
)
def aircraft_anomaly_score(
    icao24: str,
    hours: int = Query(default=24, ge=1, le=168),
    service: AnomalyService = Depends(get_anomaly_service),
) -> AnomalyReport:
    return service.report(icao24, hours)
