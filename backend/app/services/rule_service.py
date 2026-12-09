from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models import BusinessRule
from app.repositories import RuleRepository
from app.schemas.rule import RuleUpdate


class RuleService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._rules = RuleRepository(session)

    def list(self) -> list[BusinessRule]:
        return self._rules.list_all()

    def update(self, code: str, changes: RuleUpdate) -> BusinessRule:
        """BF6 : activer / désactiver une règle et modifier son seuil."""
        rule = self._rules.get(code)
        if rule is None:
            raise NotFoundError(f"Règle {code.upper()} introuvable")
        if changes.seuil is not None:
            rule.seuil = changes.seuil
        if changes.actif is not None:
            rule.actif = changes.actif
        self._session.commit()
        return rule
