from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import ROLE_UTILISATEUR, User
from app.schemas import (
    LoginRequest,
    SwaggerTokenResponse,
    TokenResponse,
    UserCreate,
    UserOut,
)
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["Authentification"])


def _authenticate(db: Session, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Compte désactivé",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un compte",
    description="Crée un compte avec le rôle utilisateur. Le rôle superviseur "
    "ne peut être attribué que par un superviseur.",
)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Un compte existe déjà avec cet email",
        )
    user = User(
        email=email,
        hashed_password=hash_password(payload.password),
        role=ROLE_UTILISATEUR,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Se connecter",
    description="Connexion en JSON (email et mot de passe). Renvoie le jeton "
    "à envoyer ensuite dans l'en-tête Authorization: Bearer <jeton>.",
)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = _authenticate(db, payload.email, payload.password)
    token, expires_in = create_access_token(user.id, user.role)
    return TokenResponse(access_token=token, expires_in=expires_in, user=user)


@router.post(
    "/token",
    response_model=SwaggerTokenResponse,
    summary="Connexion pour Swagger",
    description="Route au format formulaire, utilisée uniquement par le bouton "
    "Authorize de la documentation. Le champ username contient l'email.",
)
def token(
    form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    user = _authenticate(db, form.username, form.password)
    access_token, _ = create_access_token(user.id, user.role)
    return SwaggerTokenResponse(access_token=access_token)


@router.get(
    "/me",
    response_model=UserOut,
    summary="Utilisateur connecté",
    description="Renvoie le compte associé au jeton (utile pour recharger la session).",
)
def me(current_user: User = Depends(get_current_user)):
    return current_user
