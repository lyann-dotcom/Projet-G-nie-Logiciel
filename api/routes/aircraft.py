from datetime import datetime
from math import ceil
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from api.deps import get_current_user, get_db, to_naive_utc
from api.schemas import (
    AircraftOut,
    LineStringGeometry,
    ObservationOut,
    Page,
    StatsOut,
    TrajectoryFeature,
    TrajectoryProperties,
)
from database.models import Aircraft, Observation, User

router = APIRouter(prefix="/aircraft", tags=["Aéronefs"])


def _get_aircraft_or_404(db: Session, icao24: str) -> Aircraft:
    aircraft = db.get(Aircraft, icao24.strip().lower())
    if aircraft is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Aéronef introuvable"
        )
    return aircraft


def _observations_query(icao24: str, start: datetime | None, end: datetime | None):
    query = select(Observation).where(Observation.icao24 == icao24)
    start, end = to_naive_utc(start), to_naive_utc(end)
    if start is not None:
        query = query.where(Observation.time >= start)
    if end is not None:
        query = query.where(Observation.time <= end)
    return query


@router.get(
    "",
    response_model=Page[AircraftOut],
    summary="Rechercher des aéronefs",
    description="Recherche par icao24 ou indicatif (search) et filtre par pays (country).",
)
def list_aircraft(
    search: str | None = Query(None, description="icao24 ou indicatif (callsign)"),
    country: str | None = Query(None, description="Pays d'immatriculation"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = select(Aircraft)
    if search:
        like = f"%{search.strip().lower()}%"
        query = query.where(
            or_(
                func.lower(Aircraft.icao24).like(like),
                func.lower(func.coalesce(Aircraft.callsign, "")).like(like),
            )
        )
    if country:
        like = f"%{country.strip().lower()}%"
        query = query.where(func.lower(func.coalesce(Aircraft.origin_country, "")).like(like))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.order_by(Aircraft.icao24).offset(offset).limit(limit)).all()
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/{icao24}", response_model=AircraftOut, summary="Fiche d'un aéronef")
def get_aircraft(
    icao24: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)
):
    return _get_aircraft_or_404(db, icao24)


@router.get(
    "/{icao24}/observations",
    response_model=Page[ObservationOut],
    summary="Observations d'un aéronef",
    description="Liste paginée, de la plus récente à la plus ancienne par défaut "
    "(paramètre order : asc ou desc). Altitude en mètres, vitesse en m/s, direction en degrés.",
)
def get_observations(
    icao24: str,
    from_: datetime | None = Query(None, alias="from", description="Début (ISO 8601 UTC)"),
    to: datetime | None = Query(None, description="Fin (ISO 8601 UTC)"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    order: Literal["asc", "desc"] = Query("desc"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    aircraft = _get_aircraft_or_404(db, icao24)
    query = _observations_query(aircraft.icao24, from_, to)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    ordering = Observation.time.desc() if order == "desc" else Observation.time.asc()
    items = db.scalars(query.order_by(ordering).offset(offset).limit(limit)).all()
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get(
    "/{icao24}/trajectory",
    response_model=TrajectoryFeature,
    summary="Trajectoire d'un aéronef (GeoJSON)",
    description="Renvoie toute la trajectoire en une requête, sans pagination. Coordonnées "
    "[longitude, latitude, altitude en mètres]. Au-delà de max_points, le serveur "
    "sous-échantillonne (plafond 5000).",
)
def get_trajectory(
    icao24: str,
    from_: datetime | None = Query(None, alias="from", description="Début (ISO 8601 UTC)"),
    to: datetime | None = Query(None, description="Fin (ISO 8601 UTC)"),
    max_points: int = Query(1000, ge=2, le=5000),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    aircraft = _get_aircraft_or_404(db, icao24)
    query = _observations_query(aircraft.icao24, from_, to)
    rows = db.scalars(query.order_by(Observation.time.asc())).all()
    if len(rows) > max_points:
        rows = rows[:: ceil(len(rows) / max_points)]
    return TrajectoryFeature(
        geometry=LineStringGeometry(
            coordinates=[[o.lon, o.lat, o.altitude or 0.0] for o in rows]
        ),
        properties=TrajectoryProperties(
            icao24=aircraft.icao24,
            start=rows[0].time if rows else None,
            end=rows[-1].time if rows else None,
            point_count=len(rows),
            times=[o.time for o in rows],
            speeds=[o.velocity for o in rows],
            headings=[o.heading for o in rows],
        ),
    )


@router.get(
    "/{icao24}/stats",
    response_model=StatsOut,
    summary="Statistiques de vol",
    description="Nombre d'observations, durée (minutes), altitude (m) et vitesse (m/s) : "
    "minimum, maximum et moyenne. Un champ vaut null si la valeur n'existe pas.",
)
def get_stats(
    icao24: str,
    from_: datetime | None = Query(None, alias="from", description="Début (ISO 8601 UTC)"),
    to: datetime | None = Query(None, description="Fin (ISO 8601 UTC)"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    aircraft = _get_aircraft_or_404(db, icao24)
    base = _observations_query(aircraft.icao24, from_, to).subquery()
    row = db.execute(
        select(
            func.count(),
            func.min(base.c.time),
            func.max(base.c.time),
            func.min(base.c.altitude),
            func.max(base.c.altitude),
            func.avg(base.c.altitude),
            func.min(base.c.velocity),
            func.max(base.c.velocity),
            func.avg(base.c.velocity),
        )
    ).one()
    count, start, end, alt_min, alt_max, alt_avg, vel_min, vel_max, vel_avg = row

    def _round(value):
        return round(float(value), 2) if value is not None else None

    duration = (
        round((end - start).total_seconds() / 60, 2)
        if start is not None and end is not None
        else None
    )
    return StatsOut(
        icao24=aircraft.icao24,
        observations=count,
        start=start,
        end=end,
        duration_min=duration,
        altitude_min=alt_min,
        altitude_max=alt_max,
        altitude_mean=_round(alt_avg),
        velocity_min=vel_min,
        velocity_max=vel_max,
        velocity_mean=_round(vel_avg),
    )
