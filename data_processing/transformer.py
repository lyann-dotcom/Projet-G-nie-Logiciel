
# data_processing/transformer.py

from datetime import datetime, timezone
from typing import Optional

from .models import AircraftObservation


class DataTransformer:

    @staticmethod
    def timestamp_to_datetime(
        timestamp: Optional[int]
    ) -> Optional[datetime]:

        if timestamp is None:
            return None

        return datetime.fromtimestamp(
            timestamp,
            tz=timezone.utc
        )

    @staticmethod
    def meters_per_second_to_kmh(
        velocity: Optional[float]
    ) -> Optional[float]:

        if velocity is None:
            return None

        return velocity * 3.6

    def transform_observation(self, observation):

        # Conversion des timestamps
        if isinstance(observation.time_position, (int, float)):
            observation.time_position = (
                self.timestamp_to_datetime(
                    observation.time_position
                )
            )

        if isinstance(observation.last_contact, (int, float)):
            observation.last_contact = (
                self.timestamp_to_datetime(
                    observation.last_contact
                )
            )

        # Conversion vitesse m/s vers km/h
        if observation.velocity is not None:
            observation.velocity = (
                self.meters_per_second_to_kmh(
                    observation.velocity
                )
            )

        # Conversion altitude : on conserve les mètres
        # Conversion direction : on conserve les degrés

        return observation

    def transform_batch(self, observations):

        return [
            self.transform_observation(observation)
            for observation in observations
        ]
