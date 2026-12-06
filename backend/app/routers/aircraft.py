from datetime import datetime, timezone
from math import ceil
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app import fake_data
from app.deps import get_current_user
from app.models import User
from app.schemas_aircraft import (
    AircraftListResponse,
    AircraftOut,
    LineStringGeometry,
    ObservationListResponse,
    StatsOut,
    TrajectoryFeature,
    TrajectoryProperties,
)

router = APIRouter(prefix="/aircraft", tags=["Aéronefs"])


def _as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _get_observations_or_404(
    icao24: str, start: datetime | None, end: datetime | None
) -> list[dict]:
    observations = fake_data.get_observations(icao24)
    if observations is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Aéronef introuvable"
        )
    start, end = _as_utc(start), _as_utc(end)
    if start is not None:
        observations = [o for o in observations if o["time"] >= start]
    if end is not None:
        observations = [o for o in observations if o["time"] <= end]
    return observations


@router.get(
    "",
    response_model=AircraftListResponse,
    summary="Rechercher des aéronefs",
    description="Recherche par icao24 ou indicatif (search) et filtre par pays d'origine.",
)
def list_aircraft(
    search: str | None = Query(None, description="icao24 ou indicatif (callsign)"),
    country: str | None = Query(None, description="Pays d'origine"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    _: User = Depends(get_current_user),
):
    items = fake_data.list_aircraft(search, country)
    return AircraftListResponse(
        items=items[offset : offset + limit],
        total=len(items),
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{icao24}",
    response_model=AircraftOut,
    summary="Fiche d'un aéronef",
)
def get_aircraft(icao24: str, _: User = Depends(get_current_user)):
    aircraft = fake_data.find_aircraft(icao24)
    if aircraft is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Aéronef introuvable"
        )
    return aircraft


@router.get(
    "/{icao24}/observations",
    response_model=ObservationListResponse,
    summary="Observations d'un aéronef",
    description="Liste paginée, de la plus récente à la plus ancienne par défaut "
    "(paramètre order : asc ou desc). Altitude en mètres, vitesse en m/s, "
    "direction en degrés.",
)
def get_observations(
    icao24: str,
    from_: datetime | None = Query(None, alias="from", description="Début (ISO 8601 UTC)"),
    to: datetime | None = Query(None, description="Fin (ISO 8601 UTC)"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    order: Literal["asc", "desc"] = Query("desc"),
    _: User = Depends(get_current_user),
):
    observations = _get_observations_or_404(icao24, from_, to)
    observations = sorted(
        observations, key=lambda o: o["time"], reverse=(order == "desc")
    )
    return ObservationListResponse(
        items=observations[offset : offset + limit],
        total=len(observations),
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{icao24}/trajectory",
    response_model=TrajectoryFeature,
    summary="Trajectoire d'un aéronef (GeoJSON)",
    description="Renvoie toute la trajectoire en une requête, sans pagination. "
    "Coordonnées [longitude, latitude, altitude en mètres]. Au-delà de "
    "max_points, le serveur sous-échantillonne (plafond 5000).",
)
def get_trajectory(
    icao24: str,
    from_: datetime | None = Query(None, alias="from", description="Début (ISO 8601 UTC)"),
    to: datetime | None = Query(None, description="Fin (ISO 8601 UTC)"),
    max_points: int = Query(1000, ge=2, le=5000),
    _: User = Depends(get_current_user),
):
    observations = _get_observations_or_404(icao24, from_, to)
    if len(observations) > max_points:
        step = ceil(len(observations) / max_points)
        observations = observations[::step]

    return TrajectoryFeature(
        geometry=LineStringGeometry(
            coordinates=[
                [o["lon"], o["lat"], o["altitude"] or 0.0] for o in observations
            ]
        ),
        properties=TrajectoryProperties(
            icao24=icao24.lower(),
            start=observations[0]["time"] if observations else None,
            end=observations[-1]["time"] if observations else None,
            point_count=len(observations),
            times=[o["time"] for o in observations],
            speeds=[o["velocity"] for o in observations],
            headings=[o["heading"] for o in observations],
        ),
    )


@router.get(
    "/{icao24}/stats",
    response_model=StatsOut,
    summary="Statistiques de vol",
    description="Nombre d'observations, durée (minutes), altitude (m) et "
    "vitesse (m/s) : minimum, maximum et moyenne. Un champ vaut null si la "
    "valeur n'existe pas.",
)
def get_stats(
    icao24: str,
    from_: datetime | None = Query(None, alias="from", description="Début (ISO 8601 UTC)"),
    to: datetime | None = Query(None, description="Fin (ISO 8601 UTC)"),
    _: User = Depends(get_current_user),
):
    observations = _get_observations_or_404(icao24, from_, to)
    altitudes = [o["altitude"] for o in observations if o["altitude"] is not None]
    speeds = [o["velocity"] for o in observations if o["velocity"] is not None]

    def _mean(values: list[float]) -> float | None:
        return round(sum(values) / len(values), 2) if values else None

    start = observations[0]["time"] if observations else None
    end = observations[-1]["time"] if observations else None
    duration_min = (
        round((end - start).total_seconds() / 60, 2)
        if start is not None and end is not None
        else None
    )

    return StatsOut(
        icao24=icao24.lower(),
        observations=len(observations),
        start=start,
        end=end,
        duration_min=duration_min,
        altitude_min=min(altitudes) if altitudes else None,
        altitude_max=max(altitudes) if altitudes else None,
        altitude_mean=_mean(altitudes),
        velocity_min=min(speeds) if speeds else None,
        velocity_max=max(speeds) if speeds else None,
        velocity_mean=_mean(speeds),
    )
