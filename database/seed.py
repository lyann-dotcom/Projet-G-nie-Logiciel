"""Données initiales : les cinq règles métier avec des seuils PROVISOIRES.

Les vrais seuils sont à définir par B (spécification des règles). Le superviseur peut
ensuite les modifier depuis le dashboard (PUT /api/v1/rules/{id}).
"""
from sqlalchemy import select

from database.models import Rule

DEFAULT_RULES = [
    {"id": "R1", "description": "Délai depuis le dernier contact", "threshold": 60.0, "unit": "s"},
    {"id": "R2", "description": "Ancienneté de la position", "threshold": 30.0, "unit": "s"},
    {"id": "R3", "description": "Variation d'altitude", "threshold": 1000.0, "unit": "m"},
    {"id": "R4", "description": "Variation de vitesse", "threshold": 50.0, "unit": "m/s"},
    {"id": "R5", "description": "Changement de direction", "threshold": 45.0, "unit": "°"},
]


def seed_rules(session):
    existing = set(session.scalars(select(Rule.id)))
    for rule in DEFAULT_RULES:
        if rule["id"] not in existing:
            session.add(Rule(**rule))
