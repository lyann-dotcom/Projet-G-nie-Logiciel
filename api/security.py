"""Mots de passe, jetons JWT et comptes de démonstration."""
from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt
from sqlalchemy import select

import config
from database.models import User

ALGORITHM = "HS256"
ROLE_UTILISATEUR = "utilisateur"
ROLE_SUPERVISEUR = "superviseur"

DEMO_USERS = [
    ("user@aerosafe.test", "user", ROLE_UTILISATEUR),
    ("admin@aerosafe.test", "admin", ROLE_SUPERVISEUR),
]


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8")[:72], bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8")[:72], password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: int, role: str) -> tuple[str, int]:
    expires_in = config.JWT_EXPIRES_SECONDS
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(seconds=expires_in),
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm=ALGORITHM), expires_in


def decode_access_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, config.JWT_SECRET, algorithms=[ALGORITHM])
    except JWTError:
        return None


def seed_demo_users(session) -> None:
    """Crée ou remet à jour les comptes de démonstration (développement uniquement :
    désactivé avec AEROSAFE_SEED_DEMO_USERS=0)."""
    for email, password, role in DEMO_USERS:
        user = session.scalar(select(User).where(User.email == email))
        if user is None:
            session.add(User(email=email, password_hash=hash_password(password), role=role))
        else:
            user.password_hash = hash_password(password)
            user.role = role
