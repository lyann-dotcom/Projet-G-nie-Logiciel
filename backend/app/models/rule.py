from __future__ import annotations

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class BusinessRule(Base):
    __tablename__ = "regles_metier"

    code: Mapped[str] = mapped_column(String(5), primary_key=True)
    nom: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    seuil: Mapped[float]
    unite: Mapped[str] = mapped_column(String(16))
    actif: Mapped[bool] = mapped_column(default=True)
