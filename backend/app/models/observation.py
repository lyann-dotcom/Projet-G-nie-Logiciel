from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime


class Observation(Base):
    """Vecteur d'état d'un aéronef à un instant donné.

    La colonne PostGIS ``geom`` (Point, 4326) est une colonne générée créée par
    ``db/init.sql`` à partir de (longitude, latitude) : elle n'est pas mappée ici.
    Les unités sont celles d'OpenSky : mètres, m/s et degrés.
    """

    __tablename__ = "observations"
    __table_args__ = (Index("ix_observations_icao24_horodatage", "icao24", "horodatage"),)

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True
    )
    icao24: Mapped[str] = mapped_column(
        String(6), ForeignKey("aeronefs.icao24", ondelete="CASCADE")
    )
    horodatage: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)
    latitude: Mapped[float]
    longitude: Mapped[float]
    altitude: Mapped[float | None]
    vitesse: Mapped[float | None]
    cap: Mapped[float | None]
    en_sol: Mapped[bool] = mapped_column(default=False)
    # Champs nécessaires aux règles R1 et R2 (voir README, « Écarts avec le CDC »).
    time_position: Mapped[datetime | None] = mapped_column(UTCDateTime())
    dernier_contact: Mapped[datetime | None] = mapped_column(UTCDateTime())
