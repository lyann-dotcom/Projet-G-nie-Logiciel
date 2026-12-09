"""Modèles de données. Les dates sont stockées en UTC, sans fuseau (« naïves »).

Les unités sont celles d'OpenSky, sans conversion : mètres, m/s, degrés.
"""
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Aircraft(Base):
    __tablename__ = "aircraft"

    icao24: Mapped[str] = mapped_column(String(6), primary_key=True)
    callsign: Mapped[Optional[str]] = mapped_column(String(16))
    # Pays déduit de l'adresse ICAO (pays d'immatriculation), pas l'origine du vol
    origin_country: Mapped[Optional[str]] = mapped_column(String(64))


class Observation(Base):
    """Un vecteur d'état OpenSky avec position valide."""
    __tablename__ = "observations"
    __table_args__ = (UniqueConstraint("icao24", "time"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    icao24: Mapped[str] = mapped_column(ForeignKey("aircraft.icao24"), index=True)
    time: Mapped[datetime] = mapped_column(DateTime, index=True)  # time_position d'OpenSky
    last_contact: Mapped[Optional[datetime]] = mapped_column(DateTime)
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    altitude: Mapped[Optional[float]] = mapped_column(Float)   # baro_altitude, sinon geo_altitude (m)
    velocity: Mapped[Optional[float]] = mapped_column(Float)   # m/s
    heading: Mapped[Optional[float]] = mapped_column(Float)    # true_track (degrés)
    on_ground: Mapped[bool] = mapped_column(Boolean, default=False)


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    icao24: Mapped[str] = mapped_column(String(6), index=True)
    rule: Mapped[str] = mapped_column(String(3), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, index=True)
    observed_value: Mapped[float] = mapped_column(Float)
    threshold: Mapped[float] = mapped_column(Float)
    criticality: Mapped[str] = mapped_column(String(10))   # low | medium | high
    message: Mapped[str] = mapped_column(String(255))


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))           # utilisateur | superviseur


class Rule(Base):
    __tablename__ = "rules"

    id: Mapped[str] = mapped_column(String(3), primary_key=True)   # R1 à R5
    description: Mapped[str] = mapped_column(String(255))
    threshold: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(10))
