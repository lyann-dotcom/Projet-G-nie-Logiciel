"""Dépendances FastAPI : sessions, services et contrôle d'accès par rôle (RBAC)."""

from __future__ import annotations

from collections.abc import Callable, Iterator

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.database import Database
from app.core.exceptions import ForbiddenError
from app.core.security import PasswordHasher, TokenService
from app.models import Role, User
from app.services import (
    AircraftService,
    AlertService,
    AnomalyService,
    AuthService,
    DashboardService,
    RuleService,
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


def get_db(request: Request) -> Iterator[Session]:
    database: Database = request.app.state.database
    session = database.create_session()
    try:
        yield session
    finally:
        session.close()


def get_auth_service(request: Request, db: Session = Depends(get_db)) -> AuthService:
    state = request.app.state
    hasher: PasswordHasher = state.hasher
    tokens: TokenService = state.tokens
    return AuthService(db, hasher, tokens)


def get_aircraft_service(db: Session = Depends(get_db)) -> AircraftService:
    return AircraftService(db)


def get_alert_service(db: Session = Depends(get_db)) -> AlertService:
    return AlertService(db)


def get_rule_service(db: Session = Depends(get_db)) -> RuleService:
    return RuleService(db)


def get_dashboard_service(db: Session = Depends(get_db)) -> DashboardService:
    return DashboardService(db)


def get_anomaly_service(db: Session = Depends(get_db)) -> AnomalyService:
    return AnomalyService(db)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    auth: AuthService = Depends(get_auth_service),
) -> User:
    return auth.user_from_token(token)


def require_roles(*roles: Role) -> Callable[[User], User]:
    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise ForbiddenError("Droits insuffisants pour cette opération")
        return user

    return checker


require_supervisor = require_roles(Role.SUPERVISEUR)
