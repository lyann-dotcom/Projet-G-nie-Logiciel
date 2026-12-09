from __future__ import annotations

from datetime import datetime

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime


class Aircraft(Base):
    __tablename__ = "aeronefs"

    icao24: Mapped[str] = mapped_column(String(6), primary_key=True)
    callsign: Mapped[str | None] = mapped_column(String(16), index=True)
    pays_origine: Mapped[str | None] = mapped_column(String(100), index=True)
    derniere_maj: Mapped[datetime | None] = mapped_column(UTCDateTime())
