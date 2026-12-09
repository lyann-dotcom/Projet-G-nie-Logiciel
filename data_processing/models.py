
# data_processing/models.py

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class AircraftObservation:

    icao24: str
    callsign: Optional[str]
    origin_country: Optional[str]

    observed_at: datetime
    time_position: Optional[datetime]
    last_contact: Optional[datetime]

    latitude: Optional[float]
    longitude: Optional[float]

    altitude: Optional[float]
    velocity: Optional[float]
    true_track: Optional[float]
    vertical_rate: Optional[float]

    on_ground: Optional[bool]

    def to_dict(self):
        return {
            "icao24": self.icao24,
            "callsign": self.callsign,
            "origin_country": self.origin_country,
            "observed_at": self.observed_at,
            "time_position": self.time_position,
            "last_contact": self.last_contact,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "altitude": self.altitude,
            "velocity": self.velocity,
            "true_track": self.true_track,
            "vertical_rate": self.vertical_rate,
            "on_ground": self.on_ground
        }
