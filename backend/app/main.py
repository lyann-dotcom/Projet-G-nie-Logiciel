"""Point d'entrée de l'API FastAPI : ``uvicorn app.main:app``."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import api_router
from app.core.config import Settings, get_settings
from app.core.database import Database
from app.core.exceptions import DomainError
from app.core.security import PasswordHasher, TokenService
from app.services import Seeder

logger = logging.getLogger("aerosafe.api")


def create_app(settings: Settings | None = None, database: Database | None = None) -> FastAPI:
    """Fabrique l'application (paramétrable pour les tests)."""
    settings = settings or get_settings()
    database = database or Database(settings.database_url)
    hasher = PasswordHasher(settings.bcrypt_rounds)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if settings.auto_create_tables:
            database.create_all()
        with database.session_scope() as session:
            Seeder(session, hasher, settings).run()
        logger.info("AeroSafe API prête")
        yield

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="Surveillance et analyse des données aéronautiques (OpenSky Network).",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.database = database
    app.state.hasher = hasher
    app.state.tokens = TokenService(
        settings.jwt_secret, settings.jwt_algorithm, settings.access_token_expire_minutes
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(DomainError)
    async def domain_error_handler(_: Request, exc: DomainError) -> JSONResponse:
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
        return JSONResponse({"detail": exc.message}, status_code=exc.status_code, headers=headers)

    app.include_router(api_router)
    return app


app = create_app()
