"""Configuration de l'application (variables d'environnement / fichier .env)."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "AeroSafe API"
    database_url: str = "postgresql+psycopg://aerosafe:aerosafe@db:5432/aerosafe"
    auto_create_tables: bool = True

    # --- Sécurité ---
    jwt_secret: str = "change-me-in-production-use-32-bytes-min"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    bcrypt_rounds: int = 12
    cors_origins: str = "http://localhost:3000,http://localhost:5173"

    # --- Comptes de démonstration créés au démarrage (à changer en production) ---
    seed_supervisor_email: str = "superviseur@aerosafe.dev"
    seed_supervisor_password: str = "Superviseur123!"
    seed_user_email: str = "utilisateur@aerosafe.dev"
    seed_user_password: str = "Utilisateur123!"

    # --- Ingestion ---
    ingestion_source: str = "opensky"  # "opensky" | "simulation"
    ingestion_interval_seconds: int = 15
    observation_retention_hours: int = 48
    alert_cooldown_seconds: int = 300
    simulation_flights: int = 15

    # --- OpenSky Network ---
    opensky_base_url: str = "https://opensky-network.org/api"
    opensky_auth_url: str = (
        "https://auth.opensky-network.org/auth/realms/opensky-network"
        "/protocol/openid-connect/token"
    )
    opensky_client_id: str | None = None
    opensky_client_secret: str | None = None
    # lamin,lomin,lamax,lomax (vide = monde entier). Par défaut : France métropolitaine.
    opensky_bbox: str = "41.0,-5.5,51.5,10.0"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def opensky_bbox_params(self) -> dict[str, float]:
        parts = [p.strip() for p in self.opensky_bbox.split(",") if p.strip()]
        if len(parts) != 4:
            return {}
        lamin, lomin, lamax, lomax = (float(p) for p in parts)
        return {"lamin": lamin, "lomin": lomin, "lamax": lamax, "lomax": lomax}


@lru_cache
def get_settings() -> Settings:
    return Settings()
