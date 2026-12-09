from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import PasswordHasher, TokenService
from app.models import Role, User
from app.repositories import UserRepository


class AuthService:
    def __init__(self, session: Session, hasher: PasswordHasher, tokens: TokenService) -> None:
        self._session = session
        self._users = UserRepository(session)
        self._hasher = hasher
        self._tokens = tokens

    def register(self, email: str, password: str) -> User:
        """Crée un compte au profil Utilisateur (le rôle Superviseur est attribué à part)."""
        if self._users.get_by_email(email):
            raise ConflictError("Un compte existe déjà avec cet e-mail")
        user = self._users.add(
            User(
                email=email.strip().lower(),
                mot_de_passe_hash=self._hasher.hash(password),
                role=Role.UTILISATEUR,
            )
        )
        self._session.commit()
        return user

    def authenticate(self, email: str, password: str) -> User:
        user = self._users.get_by_email(email)
        # Même message pour e-mail inconnu / mauvais mot de passe : pas d'énumération de comptes.
        if user is None or not self._hasher.verify(password, user.mot_de_passe_hash):
            raise AuthenticationError("Identifiants incorrects")
        return user

    def issue_token(self, user: User) -> str:
        return self._tokens.create_token(subject=str(user.id), role=user.role.value)

    def user_from_token(self, token: str) -> User:
        payload = self._tokens.decode(token)
        try:
            user = self._users.get(int(payload["sub"]))
        except (KeyError, ValueError) as exc:
            raise AuthenticationError("Jeton invalide") from exc
        if user is None:
            raise AuthenticationError("Utilisateur introuvable")
        return user
