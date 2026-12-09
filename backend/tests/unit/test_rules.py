"""Tests unitaires du moteur de règles : cas nominaux et cas limites (R1 à R5)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.rules import (
    AltitudeVariationRule,
    HeadingChangeRule,
    LastContactDelayRule,
    ObservationSnapshot,
    PositionAgeRule,
    RuleConfig,
    RuleEngine,
    Severity,
    SeverityClassifier,
    SpeedVariationRule,
    default_rules,
)

T0 = datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC)


def snap(seconds: float = 0, **kwargs) -> ObservationSnapshot:
    return ObservationSnapshot(
        icao24="394a01", timestamp=T0 + timedelta(seconds=seconds), **kwargs
    )


def configs(**overrides: float) -> dict[str, RuleConfig]:
    base = {r.code: RuleConfig(r.code, r.default_threshold, True) for r in default_rules()}
    for code, value in overrides.items():
        base[code] = RuleConfig(code, value, True)
    return base


class TestR1LastContact:
    rule = LastContactDelayRule()

    def test_nominal_no_trigger(self):
        cur = snap(0, last_contact=T0 - timedelta(seconds=10))
        assert self.rule.compute(cur, None) == 10
        assert not self.rule.is_triggered(10, 300)

    def test_trigger_above_threshold(self):
        cur = snap(0, last_contact=T0 - timedelta(seconds=420))
        assert self.rule.is_triggered(self.rule.compute(cur, None), 300)

    def test_boundary_equal_is_not_triggered(self):
        assert not self.rule.is_triggered(300, 300)

    def test_missing_field(self):
        assert self.rule.compute(snap(0), None) is None


class TestR2PositionAge:
    rule = PositionAgeRule()

    def test_trigger(self):
        cur = snap(0, time_position=T0 - timedelta(seconds=200))
        assert self.rule.compute(cur, None) == 200
        assert self.rule.is_triggered(200, 180)

    def test_no_trigger(self):
        cur = snap(0, time_position=T0 - timedelta(seconds=30))
        assert not self.rule.is_triggered(self.rule.compute(cur, None), 180)

    def test_missing_field(self):
        assert self.rule.compute(snap(0), None) is None


class TestR3Altitude:
    rule = AltitudeVariationRule()

    def test_trigger(self):
        prev, cur = snap(0, altitude=10000), snap(10, altitude=10300)
        assert self.rule.compute(cur, prev) == pytest.approx(30.0)
        assert self.rule.is_triggered(30.0, 25)

    def test_descent_uses_absolute_value(self):
        prev, cur = snap(0, altitude=10000), snap(10, altitude=9700)
        assert self.rule.compute(cur, prev) == pytest.approx(30.0)

    def test_no_trigger_nominal(self):
        prev, cur = snap(0, altitude=10000), snap(10, altitude=10050)
        assert not self.rule.is_triggered(self.rule.compute(cur, prev), 25)

    def test_no_previous(self):
        assert self.rule.compute(snap(0, altitude=10000), None) is None

    def test_zero_or_negative_dt(self):
        prev, cur = snap(5, altitude=10000), snap(5, altitude=12000)
        assert self.rule.compute(cur, prev) is None

    def test_ignored_on_ground(self):
        prev = snap(0, altitude=0, on_ground=True)
        cur = snap(10, altitude=500, on_ground=False)
        assert self.rule.compute(cur, prev) is None


class TestR4Speed:
    rule = SpeedVariationRule()

    def test_trigger(self):
        prev, cur = snap(0, speed=200), snap(10, speed=400)
        assert self.rule.compute(cur, prev) == pytest.approx(20.0)
        assert self.rule.is_triggered(20.0, 15)

    def test_no_trigger(self):
        prev, cur = snap(0, speed=200), snap(10, speed=205)
        assert not self.rule.is_triggered(self.rule.compute(cur, prev), 15)

    def test_missing_speed(self):
        assert self.rule.compute(snap(10), snap(0, speed=200)) is None


class TestR5Heading:
    rule = HeadingChangeRule()

    def test_trigger(self):
        prev, cur = snap(0, heading=90), snap(10, heading=180)
        assert self.rule.compute(cur, prev) == 90
        assert self.rule.is_triggered(90, 45)

    def test_wraparound_350_to_10_is_20_degrees(self):
        prev, cur = snap(0, heading=350), snap(10, heading=10)
        assert self.rule.compute(cur, prev) == pytest.approx(20.0)

    def test_wraparound_not_triggered(self):
        prev, cur = snap(0, heading=350), snap(10, heading=10)
        assert not self.rule.is_triggered(self.rule.compute(cur, prev), 45)

    def test_window_longer_than_30s_is_ignored(self):
        prev, cur = snap(0, heading=0), snap(31, heading=170)
        assert self.rule.compute(cur, prev) is None

    def test_window_exactly_30s_is_applied(self):
        prev, cur = snap(0, heading=0), snap(30, heading=170)
        assert self.rule.compute(cur, prev) == 170


class TestSeverity:
    @pytest.mark.parametrize(
        ("observed", "expected"),
        [(310, Severity.FAIBLE), (450, Severity.MOYEN), (900, Severity.CRITIQUE)],
    )
    def test_classify(self, observed, expected):
        assert SeverityClassifier().classify(observed, 300) == expected


class TestEngine:
    def test_no_detection_on_nominal_flight(self):
        prev = snap(0, altitude=10000, speed=230, heading=90, last_contact=T0)
        cur = snap(15, altitude=10020, speed=231, heading=92, last_contact=T0 + timedelta(seconds=14))
        assert RuleEngine().evaluate(cur, prev, configs()) == []

    def test_multiple_detections_and_traceability(self):
        prev = snap(0, altitude=10000, speed=200, heading=0)
        cur = snap(10, altitude=10500, speed=400, heading=120)
        found = {d.rule_code: d for d in RuleEngine().evaluate(cur, prev, configs())}
        assert set(found) == {"R3", "R4", "R5"}
        assert found["R3"].observed_value == pytest.approx(50.0)
        assert found["R3"].threshold == 25.0

    def test_inactive_rule_is_skipped(self):
        prev, cur = snap(0, altitude=10000), snap(10, altitude=10500)
        cfg = configs()
        cfg["R3"] = RuleConfig("R3", 25.0, active=False)
        assert RuleEngine().evaluate(cur, prev, cfg) == []

    def test_threshold_change_is_taken_into_account(self):
        prev, cur = snap(0, altitude=10000), snap(10, altitude=10500)
        assert RuleEngine().evaluate(cur, prev, configs(R3=100.0)) == []

    def test_unknown_config_is_skipped(self):
        prev, cur = snap(0, altitude=10000), snap(10, altitude=10500)
        assert RuleEngine().evaluate(cur, prev, {}) == []
