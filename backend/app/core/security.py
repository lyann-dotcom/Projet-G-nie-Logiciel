"""Hachage des mots de passe (bcrypt) et jetons JWT."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import bcrypt
import jwt

from app.core.exceptions import AuthenticationError
from app.utils.time import utcnow

_BCRYPT_MAX_BYTES = 72


class PasswordHasher:
    def __init__(self, rounds: int = 12) -> None:
        self._rounds = rounds

    def hash(self, password: str) -> str:
        return bcrypt.hashpw(self._prepare(password), bcrypt.gensalt(self._rounds)).decode()

    def verify(self, password: str, hashed: str) -> bool:
        try:
            return bcrypt.checkpw(self._prepare(password), hashed.encode())
        except ValueError:
            return False

    @staticmethod
    def _prepare(password: str) -> bytes:
        return password.encode("utf-8")[:_BCRYPT_MAX_BYTES]


class TokenService:
    def __init__(self, secret: str, algorithm: str = "HS256", expire_minutes: int = 60) -> None:
        self._secret = secret
        self._algorithm = algorithm
        self._expire = timedelta(minutes=expire_minutes)

    def create_token(self, subject: str, role: str) -> str:
        now = utcnow()
        payload = {"sub": subject, "role": role, "iat": now, "exp": now + self._expire}
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def decode(self, token: str) -> dict[str, Any]:
        try:
            return jwt.decode(token, self._secret, algorithms=[self._algorithm])
        except jwt.PyJWTError as exc:
            raise AuthenticationError("Jeton invalide ou expiré") from exc
