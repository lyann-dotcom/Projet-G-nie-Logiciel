"""Alertes et règles PROVISOIRES (en mémoire), en attendant les tables de B.

Seuils, unités, criticités et statuts sont des valeurs de départ, à
remplacer par ceux définis par B.
"""
from datetime import datetime, timedelta, timezone

_NOW = datetime(2026, 11, 9, 9, 0, 0, tzinfo=timezone.utc)

RULES = [
    {
        "id": "R1",
        "name": "Délai depuis le dernier contact",
        "description": "Détection d'un délai trop important depuis le dernier contact.",
        "threshold": 300.0,
        "unit": "s",
        "enabled": True,
        "updated_at": _NOW,
    },
    {
        "id": "R2",
        "name": "Position trop ancienne",
        "description": "Détection d'une position devenue trop ancienne.",
        "threshold": 120.0,
        "unit": "s",
        "enabled": True,
        "updated_at": _NOW,
    },
    {
        "id": "R3",
        "name": "Variation d'altitude",
        "description": "Détection d'une variation importante d'altitude.",
        "threshold": 1500.0,
        "unit": "m",
        "enabled": True,
        "updated_at": _NOW,
    },
    {
        "id": "R4",
        "name": "Variation de vitesse",
        "description": "Détection d'une variation importante de vitesse.",
        "threshold": 80.0,
        "unit": "m/s",
        "enabled": True,
        "updated_at": _NOW,
    },
    {
        "id": "R5",
        "name": "Changement de direction",
        "description": "Détection d'un changement important de direction.",
        "threshold": 45.0,
        "unit": "°",
        "enabled": True,
        "updated_at": _NOW,
    },
]

_ICAOS = ["3944ef", "4ca7b4", "a1b2c3"]
_CRITICALITIES = ["faible", "moyenne", "elevee", None]


def _build_alerts() -> list[dict]:
    alerts = []
    for i in range(12):
        rule = RULES[i % 5]
        observed = round(rule["threshold"] * (1.1 + 0.1 * (i % 4)), 1)
        alerts.append(
            {
                "id": i + 1,
                "icao24": _ICAOS[i % 3],
                "rule": rule["id"],
                "timestamp": _NOW - timedelta(minutes=17 * i),
                "observed_value": observed,
                "threshold": rule["threshold"],
                "criticality": _CRITICALITIES[i % 4],
                "message": (
                    f"{rule['name']} : valeur observée {observed} {rule['unit']} "
                    f"pour un seuil de {rule['threshold']} {rule['unit']}."
                ),
                "status": "nouvelle" if i % 3 else "acquittee",
            }
        )
    return alerts


ALERTS = _build_alerts()


def list_alerts(
    rule: str | None = None,
    icao24: str | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
    order: str = "desc",
) -> list[dict]:
    items = ALERTS
    if rule:
        items = [a for a in items if a["rule"] == rule.upper()]
    if icao24:
        items = [a for a in items if a["icao24"] == icao24.lower()]
    if start:
        items = [a for a in items if a["timestamp"] >= start]
    if end:
        items = [a for a in items if a["timestamp"] <= end]
    return sorted(items, key=lambda a: a["timestamp"], reverse=(order == "desc"))


def get_alert(alert_id: int) -> dict | None:
    return next((a for a in ALERTS if a["id"] == alert_id), None)


def get_rule(rule_id: str) -> dict | None:
    return next((r for r in RULES if r["id"] == rule_id.upper()), None)
