"""Classe abstraite d'une règle métier."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import ClassVar

from app.rules.domain import ObservationSnapshot


class Rule(ABC):
    """Une règle calcule une grandeur observée ; elle se déclenche si elle dépasse le seuil.

    Pour ajouter une règle : hériter de ``Rule``, renseigner les métadonnées
    puis implémenter ``compute`` et l'enregistrer dans ``default_rules()``.
    """

    code: ClassVar[str]
    name: ClassVar[str]
    description: ClassVar[str]
    unit: ClassVar[str]
    default_threshold: ClassVar[float]

    @abstractmethod
    def compute(
        self, current: ObservationSnapshot, previous: ObservationSnapshot | None
    ) -> float | None:
        """Valeur observée, ou ``None`` si la règle n'est pas applicable."""

    def is_triggered(self, observed: float, threshold: float) -> bool:
        return observed > threshold

    def format_message(self, observed: float, threshold: float) -> str:
        return (
            f"{self.name} : {observed:.1f} {self.unit} observé(s) "
            f"(seuil {threshold:.1f} {self.unit})"
        )

    @staticmethod
    def delta_seconds(
        current: ObservationSnapshot, previous: ObservationSnapshot | None
    ) -> float | None:
        """Δt entre deux observations, ``None`` s'il n'est pas strictement positif."""
        if previous is None:
            return None
        dt = (current.timestamp - previous.timestamp).total_seconds()
        return dt if dt > 0 else None
