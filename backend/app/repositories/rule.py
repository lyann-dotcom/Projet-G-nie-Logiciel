from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import BusinessRule


class RuleRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self) -> list[BusinessRule]:
        return list(self._session.scalars(select(BusinessRule).order_by(BusinessRule.code)))

    def get(self, code: str) -> BusinessRule | None:
        return self._session.get(BusinessRule, code.upper())

    def add(self, rule: BusinessRule) -> BusinessRule:
        self._session.add(rule)
        self._session.flush()
        return rule
