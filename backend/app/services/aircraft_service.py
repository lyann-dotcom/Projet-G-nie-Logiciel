from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models import Aircraft, Observation
from app.repositories import AircraftRepository, AlertRepository, ObservationRepository
from app.schemas.aircraft import (
    AircraftDetail,
    FlightStats,
    ObservationOut,
    TrajectoryAlert,
    TrajectoryOut,
    TrajectoryPoint,
)
from app.utils.geo import haversine_km
from app.utils.time import utcnow

SIGNAL_TIMEOUT = timedelta(minutes=10)


class AircraftService:
    def __init__(self, session: Session) -> None:
        self._aircraft = AircraftRepository(session)
        self._observations = ObservationRepository(session)
        self._alerts = AlertRepository(session)

    # --- BF1 ---------------------------------------------------------------
    def search(
        self,
        q: str | None = None,
        icao24: str | None = None,
        callsign: str | None = None,
        country: str | None = None,
        limit: int = 50,
    ) -> list[Aircraft]:
        return self._aircraft.search(
            q=q, icao24=icao24, callsign=callsign, country=country, limit=limit
        )

    # --- BF2 ---------------------------------------------------------------
    def get_detail(self, icao24: str) -> AircraftDetail:
        aircraft = self._require(icao24)
        last = self._observations.latest(aircraft.icao24)
        return AircraftDetail(
            icao24=aircraft.icao24,
            callsign=aircraft.callsign,
            pays_origine=aircraft.pays_origine,
            derniere_maj=aircraft.derniere_maj,
            statut=self._status(last),
            alertes_actives=self._alerts.count_active(aircraft.icao24),
            derniere_observation=ObservationOut.model_validate(last) if last else None,
        )

    # --- BF3 ---------------------------------------------------------------
    def observations(self, icao24: str, hours: int) -> list[Observation]:
        aircraft = self._require(icao24)
        return self._observations.list_since(aircraft.icao24, self._since(hours))

    # --- BF4 ---------------------------------------------------------------
    def trajectory(self, icao24: str, hours: int) -> TrajectoryOut:
        aircraft = self._require(icao24)
        since = self._since(hours)
        observations = self._observations.list_since(aircraft.icao24, since)
        position_at = {o.horodatage: (o.latitude, o.longitude) for o in observations}
        alerts = [
            TrajectoryAlert(
                id=a.id,
                code_regle=a.code_regle,
                criticite=a.criticite,
                horodatage=a.horodatage,
                latitude=position_at.get(a.horodatage, (None, None))[0],
                longitude=position_at.get(a.horodatage, (None, None))[1],
                message=a.message,
            )
            for a in self._alerts.list_for_aircraft_since(aircraft.icao24, since)
        ]
        return TrajectoryOut(
            icao24=aircraft.icao24,
            points=[
                TrajectoryPoint(
                    horodatage=o.horodatage,
                    latitude=o.latitude,
                    longitude=o.longitude,
                    altitude=o.altitude,
                )
                for o in observations
            ],
            alertes=alerts,
        )

    # --- BF5 ---------------------------------------------------------------
    def stats(self, icao24: str, hours: int) -> FlightStats:
        aircraft = self._require(icao24)
        obs = self._observations.list_since(aircraft.icao24, self._since(hours))
        altitudes = [o.altitude for o in obs if o.altitude is not None]
        speeds = [o.vitesse for o in obs if o.vitesse is not None]
        distance = sum(
            haversine_km(a.latitude, a.longitude, b.latitude, b.longitude)
            for a, b in zip(obs, obs[1:], strict=False)
        )
        duration = (obs[-1].horodatage - obs[0].horodatage).total_seconds() if len(obs) > 1 else 0.0
        return FlightStats(
            icao24=aircraft.icao24,
            nb_observations=len(obs),
            duree_secondes=duration,
            distance_km=round(distance, 2),
            altitude_min=min(altitudes) if altitudes else None,
            altitude_max=max(altitudes) if altitudes else None,
            altitude_moyenne=sum(altitudes) / len(altitudes) if altitudes else None,
            vitesse_max=max(speeds) if speeds else None,
            vitesse_moyenne=sum(speeds) / len(speeds) if speeds else None,
        )

    # --- interne -----------------------------------------------------------
    def _require(self, icao24: str) -> Aircraft:
        aircraft = self._aircraft.get(icao24)
        if aircraft is None:
            raise NotFoundError(f"Aéronef {icao24.lower()} introuvable")
        return aircraft

    @staticmethod
    def _since(hours: int) -> datetime:
        return utcnow() - timedelta(hours=hours)

    @staticmethod
    def _status(last: Observation | None) -> str:
        if last is None or utcnow() - last.horodatage > SIGNAL_TIMEOUT:
            return "HORS_SIGNAL"
        return "AU_SOL" if last.en_sol else "EN_VOL"
