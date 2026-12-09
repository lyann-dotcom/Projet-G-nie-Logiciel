"""Moteur de règles : applique les règles actives et classe la criticité."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from app.rules.base import Rule
from app.rules.domain import Detection, ObservationSnapshot, RuleConfig, Severity
from app.rules.implementations import (
    AltitudeVariationRule,
    HeadingChangeRule,
    LastContactDelayRule,
    PositionAgeRule,
    SpeedVariationRule,
)


def default_rules() -> list[Rule]:
    return [
        LastContactDelayRule(),
        PositionAgeRule(),
        AltitudeVariationRule(),
        SpeedVariationRule(),
        HeadingChangeRule(),
    ]


class SeverityClassifier:
    """Criticité dynamique : fonction du rapport valeur observée / seuil."""

    def __init__(self, medium_ratio: float = 1.5, critical_ratio: float = 3.0) -> None:
        self._medium = medium_ratio
        self._critical = critical_ratio

    def classify(self, observed: float, threshold: float) -> Severity:
        if threshold <= 0:
            return Severity.CRITIQUE
        ratio = observed / threshold
        if ratio >= self._critical:
            return Severity.CRITIQUE
        if ratio >= self._medium:
            return Severity.MOYEN
        return Severity.FAIBLE


class RuleEngine:
    def __init__(
        self,
        rules: Iterable[Rule] | None = None,
        classifier: SeverityClassifier | None = None,
    ) -> None:
        self._rules: dict[str, Rule] = {r.code: r for r in (rules or default_rules())}
        self._classifier = classifier or SeverityClassifier()

    @property
    def catalog(self) -> list[Rule]:
        return list(self._rules.values())

    def evaluate(
        self,
        current: ObservationSnapshot,
        previous: ObservationSnapshot | None,
        configs: Mapping[str, RuleConfig],
    ) -> list[Detection]:
        """Compare l'état courant t à l'état précédent t-1 pour chaque règle active."""
        detections: list[Detection] = []
        for code, rule in self._rules.items():
            config = configs.get(code)
            if config is None or not config.active:
                continue
            observed = rule.compute(current, previous)
            if observed is None or not rule.is_triggered(observed, config.threshold):
                continue
            detections.append(
                Detection(
                    rule_code=code,
                    observed_value=observed,
                    threshold=config.threshold,
                    severity=self._classifier.classify(observed, config.threshold),
                    message=rule.format_message(observed, config.threshold),
                )
            )
        return detections
