from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime


class Alert(Base):
    """Alerte tracée : on conserve la valeur observée ET le seuil actif (BNF3)."""

    __tablename__ = "alertes"
    __table_args__ = (Index("ix_alertes_icao24_regle_horodatage", "icao24", "code_regle", "horodatage"),)

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True
    )
    icao24: Mapped[str] = mapped_column(
        String(6), ForeignKey("aeronefs.icao24", ondelete="CASCADE"), index=True
    )
    code_regle: Mapped[str] = mapped_column(String(5), ForeignKey("regles_metier.code"))
    horodatage: Mapped[datetime] = mapped_column(UTCDateTime(), index=True)
    valeur_observee: Mapped[float]
    seuil_applique: Mapped[float]
    criticite: Mapped[str] = mapped_column(String(10), default="FAIBLE")
    acquittee: Mapped[bool] = mapped_column(default=False, index=True)
    message: Mapped[str] = mapped_column(Text, default="")
