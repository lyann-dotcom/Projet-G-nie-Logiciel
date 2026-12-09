"""Les cinq règles, sous forme de fonctions pures (faciles à tester).

Chaque fonction reçoit l'observation courante `cur`, la précédente `prev` (ou None),
l'instant de référence `now` (UTC : la dernière observation reçue, voir engine.evaluate) et le seuil. Elle renvoie la valeur observée si la règle se déclenche,
sinon None.

HYPOTHÈSES PROVISOIRES, à valider et préciser par B :
- R1, R2 : écart entre `now` et la dernière observation de l'aéronef (R2 sur la position,
  R1 sur le dernier contact).
- R3, R4, R5 : écart entre deux observations consécutives (sans normaliser par la durée).
- Valeurs absentes ou aéronef au sol : la règle est ignorée.
"""


def angle_difference(a, b):
    """Écart angulaire le plus court entre deux caps, en degrés (359° -> 1° donne 2°)."""
    d = abs(a - b) % 360
    return min(d, 360 - d)


def r1_contact_delay(cur, prev, now, threshold):
    if cur.last_contact is None:
        return None
    delay = (now - cur.last_contact).total_seconds()
    return delay if delay > threshold else None


def r2_position_age(cur, prev, now, threshold):
    age = (now - cur.time).total_seconds()
    return age if age > threshold else None


def _variation(cur, prev, field, threshold, measure=lambda a, b: abs(a - b)):
    if prev is None or cur.on_ground or prev.on_ground:
        return None
    a, b = getattr(cur, field), getattr(prev, field)
    if a is None or b is None:
        return None
    value = measure(a, b)
    return value if value > threshold else None


def r3_altitude_variation(cur, prev, now, threshold):
    return _variation(cur, prev, "altitude", threshold)


def r4_speed_variation(cur, prev, now, threshold):
    return _variation(cur, prev, "velocity", threshold)


def r5_heading_change(cur, prev, now, threshold):
    return _variation(cur, prev, "heading", threshold, measure=angle_difference)


CHECKS = {
    "R1": r1_contact_delay,
    "R2": r2_position_age,
    "R3": r3_altitude_variation,
    "R4": r4_speed_variation,
    "R5": r5_heading_change,
}

MESSAGES = {
    "R1": "Aucun contact depuis {observed:.0f} s (seuil : {threshold:.0f} s)",
    "R2": "Dernière position vieille de {observed:.0f} s (seuil : {threshold:.0f} s)",
    "R3": "Variation d'altitude de {observed:.0f} m entre deux observations (seuil : {threshold:.0f} m)",
    "R4": "Variation de vitesse de {observed:.0f} m/s entre deux observations (seuil : {threshold:.0f} m/s)",
    "R5": "Changement de direction de {observed:.0f}° entre deux observations (seuil : {threshold:.0f}°)",
}

# R1 et R2 sont datées de l'instant de détection, les autres de l'observation concernée
DETECTION_TIME_RULES = {"R1", "R2"}
