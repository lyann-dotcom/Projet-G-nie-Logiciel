"""Les cinq règles métier déterministes R1 à R5 (cahier des charges, §4.3)."""

from __future__ import annotations

from typing import ClassVar

from app.rules.base import Rule
from app.rules.domain import ObservationSnapshot


class LastContactDelayRule(Rule):
    """R1 : t_actuel - last_contact > S1."""

    code: ClassVar[str] = "R1"
    name: ClassVar[str] = "Délai trop important depuis le dernier contact"
    description: ClassVar[str] = "Temps écoulé entre l'instant courant et le dernier contact radio."
    unit: ClassVar[str] = "s"
    default_threshold: ClassVar[float] = 300.0

    def compute(self, current, previous):
        if current.last_contact is None:
            return None
        return (current.timestamp - current.last_contact).total_seconds()


class PositionAgeRule(Rule):
    """R2 : t_actuel - time_position > S2."""

    code: ClassVar[str] = "R2"
    name: ClassVar[str] = "Position devenue trop ancienne"
    description: ClassVar[str] = "Âge de la dernière position GPS connue."
    unit: ClassVar[str] = "s"
    default_threshold: ClassVar[float] = 180.0

    def compute(self, current, previous):
        if current.time_position is None:
            return None
        return (current.timestamp - current.time_position).total_seconds()


class _KinematicRule(Rule):
    """Règles comparant t à t-1 : ignorées si l'un des deux états est au sol."""

    @staticmethod
    def _airborne(current: ObservationSnapshot, previous: ObservationSnapshot | None) -> bool:
        return previous is not None and not current.on_ground and not previous.on_ground


class AltitudeVariationRule(_KinematicRule):
    """R3 : |alt_t - alt_(t-1)| / Δt > S3."""

    code: ClassVar[str] = "R3"
    name: ClassVar[str] = "Variation importante d'altitude"
    description: ClassVar[str] = "Taux de variation d'altitude entre deux observations."
    unit: ClassVar[str] = "m/s"
    default_threshold: ClassVar[float] = 25.0

    def compute(self, current, previous):
        dt = self.delta_seconds(current, previous)
        if dt is None or not self._airborne(current, previous):
            return None
        if current.altitude is None or previous.altitude is None:
            return None
        return abs(current.altitude - previous.altitude) / dt


class SpeedVariationRule(_KinematicRule):
    """R4 : |v_t - v_(t-1)| / Δt > S4."""

    code: ClassVar[str] = "R4"
    name: ClassVar[str] = "Variation importante de vitesse"
    description: ClassVar[str] = "Accélération (ou décélération) entre deux observations."
    unit: ClassVar[str] = "m/s²"
    default_threshold: ClassVar[float] = 15.0

    def compute(self, current, previous):
        dt = self.delta_seconds(current, previous)
        if dt is None or not self._airborne(current, previous):
            return None
        if current.speed is None or previous.speed is None:
            return None
        return abs(current.speed - previous.speed) / dt


class HeadingChangeRule(_KinematicRule):
    """R5 : |Δcap| mod 360 > S5, uniquement si Δt ≤ 30 s."""

    code: ClassVar[str] = "R5"
    name: ClassVar[str] = "Changement important de direction"
    description: ClassVar[str] = "Variation angulaire du cap sur une fenêtre de 30 s maximum."
    unit: ClassVar[str] = "°"
    default_threshold: ClassVar[float] = 45.0
    max_window_seconds: ClassVar[float] = 30.0

    def compute(self, current, previous):
        dt = self.delta_seconds(current, previous)
        if dt is None or dt > self.max_window_seconds or not self._airborne(current, previous):
            return None
        if current.heading is None or previous.heading is None:
            return None
        return self.angular_difference(current.heading, previous.heading)

    @staticmethod
    def angular_difference(a: float, b: float) -> float:
        """Plus petit écart entre deux caps, dans [0, 180] (350° → 10° = 20°)."""
        diff = abs(a - b) % 360.0
        return min(diff, 360.0 - diff)

    def format_message(self, observed: float, threshold: float) -> str:
        return f"{self.name} : {observed:.0f}° (seuil {threshold:.0f}°)"
