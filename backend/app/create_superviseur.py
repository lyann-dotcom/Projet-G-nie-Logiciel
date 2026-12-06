"""Crée (ou promeut) un compte superviseur.

Usage : python -m app.create_superviseur
"""
from getpass import getpass

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import ROLE_SUPERVISEUR, User
from app.security import hash_password


def main() -> None:
    Base.metadata.create_all(bind=engine)

    email = input("Email du superviseur : ").strip().lower()
    password = getpass("Mot de passe (8 caractères minimum) : ")
    if len(password) < 8:
        print("Mot de passe trop court.")
        return

    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                email=email,
                hashed_password=hash_password(password),
                role=ROLE_SUPERVISEUR,
            )
            db.add(user)
            print("Compte superviseur créé.")
        else:
            user.role = ROLE_SUPERVISEUR
            user.hashed_password = hash_password(password)
            print("Compte existant promu superviseur, mot de passe mis à jour.")
        db.commit()


if __name__ == "__main__":
    main()
