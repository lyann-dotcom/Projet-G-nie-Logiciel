# regles_objet.py - Moteur de règles métier AeroSafe (R1 à R5)
# Version orientée objet, la plus simple possible.
# Partie "Règles et alertes".
#
# IDÉE GÉNÉRALE
# Chaque règle est une petite machine (une "classe") qui a :
#   - un réglage : le seuil
#   - un bouton : la méthode verifier(), qui examine un avion
#     et renvoie une alerte (une fiche) ou None s'il n'y a rien à signaler.
#
# R1 et R2 comparent UNE observation à l'heure actuelle.
# R3, R4 et R5 comparent DEUX observations du même avion
# (la précédente et l'actuelle).


# =========================================================
# 1. LES RÈGLES (une classe par règle)
# =========================================================

class RegleR1:
    """R1 : délai trop important depuis le dernier contact."""

    # Le réglage de la machine : plus de 60 secondes sans contact = alerte.
    seuil = 60

    # Le bouton de la machine.
    # self veut dire "cette règle-ci", donc self.seuil est le seuil de cette règle.
    def verifier(self, observation, maintenant):
        # Temps écoulé depuis le dernier signal reçu de l'avion.
        delai = maintenant - observation["last_contact"]

        # Si le délai dépasse le seuil, on crée l'alerte.
        if delai > self.seuil:
            return {
                "aeronef": observation["icao24"],
                "regle": "R1",
                "valeur_observee": delai,
                "seuil": self.seuil,
                "message": "Aucun contact depuis " + str(delai) + " secondes",
            }

        # Sinon, rien à signaler.
        return None


class RegleR2:
    """R2 : position devenue trop ancienne."""

    # Plus de 30 secondes depuis la dernière position = alerte.
    seuil = 30

    def verifier(self, observation, maintenant):
        # Temps écoulé depuis la dernière position connue de l'avion.
        delai = maintenant - observation["time_position"]

        if delai > self.seuil:
            return {
                "aeronef": observation["icao24"],
                "regle": "R2",
                "valeur_observee": delai,
                "seuil": self.seuil,
                "message": "Position vieille de " + str(delai) + " secondes",
            }
        return None


class RegleR3:
    """R3 : variation importante d'altitude."""

    # Plus de 500 mètres de variation en 10 secondes = alerte.
    seuil = 500

    # Ici, verifier() reçoit DEUX observations : l'ancienne et la récente.
    def verifier(self, precedente, actuelle):
        # abs() enlève le signe : monter ou descendre compte pareil.
        variation = abs(actuelle["baro_altitude"] - precedente["baro_altitude"])

        if variation > self.seuil:
            return {
                "aeronef": actuelle["icao24"],
                "regle": "R3",
                "valeur_observee": variation,
                "seuil": self.seuil,
                "message": "Altitude changée de " + str(variation) + " mètres en 10 secondes",
            }
        return None


class RegleR4:
    """R4 : variation importante de vitesse."""

    # Plus de 50 m/s de variation en 10 secondes = alerte.
    seuil = 50

    def verifier(self, precedente, actuelle):
        # La vitesse OpenSky est en mètres par seconde.
        variation = abs(actuelle["velocity"] - precedente["velocity"])

        if variation > self.seuil:
            return {
                "aeronef": actuelle["icao24"],
                "regle": "R4",
                "valeur_observee": variation,
                "seuil": self.seuil,
                "message": "Vitesse changée de " + str(variation) + " m/s en 10 secondes",
            }
        return None


class RegleR5:
    """R5 : changement important de direction."""

    # Plus de 90 degrés de changement en 10 secondes = alerte.
    seuil = 90

    def verifier(self, precedente, actuelle):
        # Étape 1 : écart brut entre les deux directions.
        difference = abs(actuelle["true_track"] - precedente["true_track"])

        # Étape 2 : corriger le piège de la boussole.
        # La boussole est un cercle de 360 degrés. Si l'écart brut dépasse 180,
        # le chemin le plus court passe de l'autre côté du nord.
        # Exemple : de 350 à 10, l'écart brut est 340,
        # mais le vrai virage est 360 - 340 = 20 degrés.
        if difference > 180:
            difference = 360 - difference

        # Étape 3 : comparer au seuil.
        if difference > self.seuil:
            return {
                "aeronef": actuelle["icao24"],
                "regle": "R5",
                "valeur_observee": difference,
                "seuil": self.seuil,
                "message": "Direction changée de " + str(difference) + " degrés en 10 secondes",
            }
        return None


# =========================================================
# 2. DONNÉES D'EXEMPLE (format OpenSky, supposées nettoyées)
# =========================================================

# Heure actuelle fixée à la main pour que les tests donnent toujours le même résultat.
MAINTENANT = 1730000050

# Pour R1 : une observation par avion.
avions_r1 = [
    {"icao24": "avion_ok", "last_contact": 1730000040},      # 10 s : normal
    {"icao24": "avion_limite", "last_contact": 1729999990},  # 60 s : pile au seuil, pas d'alerte
    {"icao24": "avion_perdu", "last_contact": 1729999800},   # 250 s : alerte
]

# Pour R2 : une observation par avion.
avions_r2 = [
    {"icao24": "avion_ok", "time_position": 1730000040},      # 10 s : normal
    {"icao24": "avion_limite", "time_position": 1730000020},  # 30 s : pile au seuil, pas d'alerte
    {"icao24": "avion_ancien", "time_position": 1729999980},  # 70 s : alerte
]

# Pour R3, R4 et R5 : une paire par avion (observation précédente et actuelle).
paires_r3 = [
    {"precedente": {"icao24": "avion_ok", "baro_altitude": 3500.0},
     "actuelle": {"icao24": "avion_ok", "baro_altitude": 3650.0}},       # 150 m : normal
    {"precedente": {"icao24": "avion_limite", "baro_altitude": 3500.0},
     "actuelle": {"icao24": "avion_limite", "baro_altitude": 4000.0}},   # 500 m : pile au seuil
    {"precedente": {"icao24": "avion_chute", "baro_altitude": 8000.0},
     "actuelle": {"icao24": "avion_chute", "baro_altitude": 7200.0}},    # 800 m : alerte
]

paires_r4 = [
    {"precedente": {"icao24": "avion_ok", "velocity": 210.0},
     "actuelle": {"icao24": "avion_ok", "velocity": 215.0}},            # 5 m/s : normal
    {"precedente": {"icao24": "avion_limite", "velocity": 210.0},
     "actuelle": {"icao24": "avion_limite", "velocity": 260.0}},        # 50 m/s : pile au seuil
    {"precedente": {"icao24": "avion_brutal", "velocity": 230.0},
     "actuelle": {"icao24": "avion_brutal", "velocity": 150.0}},        # 80 m/s : alerte
]

paires_r5 = [
    {"precedente": {"icao24": "avion_ok", "true_track": 80.0},
     "actuelle": {"icao24": "avion_ok", "true_track": 100.0}},          # 20 degrés : normal
    {"precedente": {"icao24": "avion_nord", "true_track": 350.0},
     "actuelle": {"icao24": "avion_nord", "true_track": 10.0}},         # 20 degrés (passage par le nord)
    {"precedente": {"icao24": "avion_limite", "true_track": 90.0},
     "actuelle": {"icao24": "avion_limite", "true_track": 180.0}},      # 90 degrés : pile au seuil
    {"precedente": {"icao24": "avion_brusque", "true_track": 10.0},
     "actuelle": {"icao24": "avion_brusque", "true_track": 200.0}},     # 170 degrés : alerte
]


# =========================================================
# 3. TESTS
# Cette partie ne s'exécute que si on lance ce fichier directement
# (python regles_objet.py). Si un autre fichier importe celui-ci,
# elle est ignorée : seules les classes sont utilisées.
# =========================================================

if __name__ == "__main__":

    print("--- R1 ---")
    regle_1 = RegleR1()  # on fabrique une règle R1 à partir de la classe
    for avion in avions_r1:
        print(avion["icao24"], "->", regle_1.verifier(avion, MAINTENANT))

    print("--- R2 ---")
    regle_2 = RegleR2()
    for avion in avions_r2:
        print(avion["icao24"], "->", regle_2.verifier(avion, MAINTENANT))

    print("--- R3 ---")
    regle_3 = RegleR3()
    for paire in paires_r3:
        print(paire["actuelle"]["icao24"], "->", regle_3.verifier(paire["precedente"], paire["actuelle"]))

    print("--- R4 ---")
    regle_4 = RegleR4()
    for paire in paires_r4:
        print(paire["actuelle"]["icao24"], "->", regle_4.verifier(paire["precedente"], paire["actuelle"]))

    print("--- R5 ---")
    regle_5 = RegleR5()
    for paire in paires_r5:
        print(paire["actuelle"]["icao24"], "->", regle_5.verifier(paire["precedente"], paire["actuelle"]))
