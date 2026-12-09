from __future__ import annotations

from abc import ABC, abstractmethod

from app.ingestion.models import StateVector


class StateSource(ABC):
    """Fournisseur de vecteurs d'état (OpenSky en réel, simulateur hors-ligne)."""

    @abstractmethod
    def fetch(self) -> list[StateVector]: ...

    def close(self) -> None:  # pragma: no cover - optionnel
        return None
