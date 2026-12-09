from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UTCDateTime
from app.utils.time import utcnow


class Role(enum.StrEnum):
    UTILISATEUR = "UTILISATEUR"
    SUPERVISEUR = "SUPERVISEUR"


class User(Base):
    __tablename__ = "utilisateurs"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(
        Enum(Role, native_enum=False, length=20), default=Role.UTILISATEUR
    )
    date_creation: Mapped[datetime] = mapped_column(UTCDateTime(), default=utcnow)
