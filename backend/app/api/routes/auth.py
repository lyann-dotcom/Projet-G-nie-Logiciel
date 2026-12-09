from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import get_auth_service, get_current_user
from app.models import User
from app.schemas.auth import RegisterRequest, TokenResponse, UserOut
from app.services import AuthService

router = APIRouter(prefix="/auth", tags=["Authentification"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, auth: AuthService = Depends(get_auth_service)) -> User:
    return auth.register(payload.email, payload.password)


@router.post("/login", response_model=TokenResponse)
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    auth: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """Le champ ``username`` du formulaire OAuth2 contient l'adresse e-mail."""
    user = auth.authenticate(form.username, form.password)
    return TokenResponse(access_token=auth.issue_token(user), role=user.role)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> User:
    return user
