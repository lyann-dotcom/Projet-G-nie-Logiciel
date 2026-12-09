"""Connexion à la base (config.DATABASE_URL), sessions et initialisation des tables."""
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import config
from database.models import Base
from database.seed import seed_rules

_connect_args = {"check_same_thread": False} if config.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(config.DATABASE_URL, connect_args=_connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


@contextmanager
def session_scope():
    """Session avec validation automatique (commit) ou annulation (rollback) en cas d'erreur."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db():
    """Crée les tables si besoin et insère les règles par défaut."""
    Base.metadata.create_all(engine)
    with session_scope() as session:
        seed_rules(session)
