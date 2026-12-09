
# data_processing/analyzer.py

from datetime import datetime, timezone


class FlightAnalyzer:

    @staticmethod
    def calculate_altitude_variation(previous, current):

        if previous.altitude is None or current.altitude is None:
            return None

        return current.altitude - previous.altitude

    @staticmethod
    def calculate_speed_variation(previous, current):

        if previous.velocity is None or current.velocity is None:
            return None

        return current.velocity - previous.velocity

    @staticmethod
    def calculate_direction_variation(previous, current):

        if previous.true_track is None or current.true_track is None:
            return None

        difference = current.true_track - previous.true_track

        # Gérer le passage de 359° à 0°
        return (difference + 180) % 360 - 180

    @staticmethod
    def calculate_contact_delay(observation, now=None):

        if observation.last_contact is None:
            return None

        if now is None:
            now = datetime.now(timezone.utc)

        return (
            now - observation.last_contact
        ).total_seconds()

    @staticmethod
    def calculate_position_age(observation, now=None):

        if observation.time_position is None:
            return None

        if now is None:
            now = datetime.now(timezone.utc)

        return (
            now - observation.time_position
        ).total_seconds()

    def analyze_pair(self, previous, current):

        return {
            "icao24": current.icao24,

            "altitude_variation": (
                self.calculate_altitude_variation(
                    previous, current
                )
            ),

            "speed_variation": (
                self.calculate_speed_variation(
                    previous, current
                )
            ),

            "direction_variation": (
                self.calculate_direction_variation(
                    previous, current
                )
            ),

            "contact_delay_seconds": (
                self.calculate_contact_delay(current)
            ),

            "position_age_seconds": (
                self.calculate_position_age(current)
            )
        }

    def analyze_trajectory(self, observations):

        # Regrouper les observations par aéronef
        aircraft_groups = {}

        for observation in observations:

            aircraft_groups.setdefault(
                observation.icao24, []
            ).append(observation)

        results = []

        for icao24, group in aircraft_groups.items():

            group.sort(
                key=lambda obs: obs.observed_at
            )

            for i in range(1, len(group)):

                previous = group[i - 1]
                current = group[i]

                results.append(
                    self.analyze_pair(previous, current)
                )

        return results
