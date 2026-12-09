"""Initialisation idempotente : règles par défaut et comptes de démonstration."""

from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import PasswordHasher
from app.models import BusinessRule, Role, User
from app.repositories import RuleRepository, UserRepository
from app.rules import Rule, default_rules


class Seeder:
    def __init__(
        self,
        session: Session,
        hasher: PasswordHasher,
        settings: Settings,
        rules: Iterable[Rule] | None = None,
    ) -> None:
        self._session = session
        self._hasher = hasher
        self._settings = settings
        self._catalog = list(rules or default_rules())

    def run(self) -> None:
        self._seed_rules()
        self._seed_users()
        self._session.commit()

    def _seed_rules(self) -> None:
        repo = RuleRepository(self._session)
        for rule in self._catalog:
            if repo.get(rule.code) is None:
                repo.add(
                    BusinessRule(
                        code=rule.code,
                        nom=rule.name,
                        description=rule.description,
                        seuil=rule.default_threshold,
                        unite=rule.unit,
                        actif=True,
                    )
                )

    def _seed_users(self) -> None:
        repo = UserRepository(self._session)
        s = self._settings
        for email, password, role in (
            (s.seed_supervisor_email, s.seed_supervisor_password, Role.SUPERVISEUR),
            (s.seed_user_email, s.seed_user_password, Role.UTILISATEUR),
        ):
            if repo.get_by_email(email) is None:
                repo.add(
                    User(
                        email=email.lower(),
                        mot_de_passe_hash=self._hasher.hash(password),
                        role=role,
                    )
                )
