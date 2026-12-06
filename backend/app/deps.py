from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ROLE_SUPERVISEUR, User
from app.security import decode_access_token

# tokenUrl : route utilisée par le bouton "Authorize" de Swagger (créée à l'étape 5)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Renvoie l'utilisateur connecté, ou 401 si le jeton est absent, invalide ou expiré."""
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Non authentifié : jeton invalide ou expiré",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_access_token(token)
    if payload is None or "sub" not in payload:
        raise credentials_error

    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError):
        raise credentials_error

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise credentials_error

    return user


def require_superviseur(current_user: User = Depends(get_current_user)) -> User:
    """Autorise uniquement le superviseur, sinon 403."""
    if current_user.role != ROLE_SUPERVISEUR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès refusé : rôle superviseur requis",
        )
    return current_user
