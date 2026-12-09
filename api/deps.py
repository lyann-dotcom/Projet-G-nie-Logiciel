"""Dépendances communes : session de base, utilisateur connecté, contrôle du rôle."""
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from api.security import ROLE_SUPERVISEUR, decode_access_token
from database.models import User
from database.session import SessionLocal

# tokenUrl : route utilisée par le bouton "Authorize" de Swagger
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def to_naive_utc(value: datetime | None) -> datetime | None:
    """La base stocke des dates UTC sans fuseau : on convertit les filtres from et to."""
    if value is None or value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    """Renvoie l'utilisateur connecté, ou 401 si le jeton est absent, invalide ou expiré."""
    error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Non authentifié : jeton invalide ou expiré",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None or "sub" not in payload:
        raise error
    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError):
        raise error
    user = db.get(User, user_id)
    if user is None:
        raise error
    return user


def require_superviseur(current_user: User = Depends(get_current_user)) -> User:
    """Autorise uniquement le superviseur, sinon 403."""
    if current_user.role != ROLE_SUPERVISEUR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès refusé : rôle superviseur requis",
        )
    return current_user
