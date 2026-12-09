
# data_processing/cleaner.py

import math
from typing import List
from .models import AircraftObservation


class DataCleaner:

    @staticmethod
    def clean_callsign(callsign):
        if callsign is None:
            return None

        callsign = callsign.strip()
        return callsign if callsign else None

    @staticmethod
    def is_valid_coordinates(latitude, longitude):
        if latitude is None or longitude is None:
            return True  # Position manquante autorisée

        return (
            -90 <= latitude <= 90
            and -180 <= longitude <= 180
        )

    @staticmethod
    def is_valid_number(value):
        return (
            value is None
            or (
                isinstance(value, (int, float))
                and math.isfinite(value)
            )
        )

    def clean_observation(self, observation):
        # Identifiant obligatoire
        if not observation.icao24:
            return None

        observation.icao24 = observation.icao24.strip().lower()

        if not observation.icao24:
            return None

        # Nettoyage de l'indicatif
        observation.callsign = self.clean_callsign(
            observation.callsign
        )

        # Vérification des coordonnées
        if not self.is_valid_coordinates(
            observation.latitude,
            observation.longitude
        ):
            return None

        # Vérification des valeurs numériques
        numeric_fields = [
            observation.latitude,
            observation.longitude,
            observation.altitude,
            observation.velocity,
            observation.true_track,
            observation.vertical_rate
        ]

        if not all(
            self.is_valid_number(value)
            for value in numeric_fields
        ):
            return None

        # Vérification des valeurs physiques
        if observation.velocity is not None and observation.velocity < 0:
            return None

        if observation.altitude is not None:
            if not -1000 <= observation.altitude <= 30000:
                return None

        if observation.true_track is not None:
            if not 0 <= observation.true_track < 360:
                return None

        return observation

    def clean_batch(self, observations: List[AircraftObservation]):

        cleaned = []
        seen = set()

        for observation in observations:

            observation = self.clean_observation(observation)

            if observation is None:
                continue

            # Éviter les doublons dans le même lot
            key = (
                observation.icao24,
                observation.observed_at
            )

            if key in seen:
                continue

            seen.add(key)
            cleaned.append(observation)

        return cleaned
