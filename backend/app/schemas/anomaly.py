from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class AnomalyPoint(BaseModel):
    horodatage: datetime
    score: float
    is_anomaly: bool
    regle_declenchee: bool  # une alerte du moteur de règles existe-t-elle à cet instant ?


class AnomalyReport(BaseModel):
    icao24: str
    nb_points: int
    nb_anomalies_ia: int
    nb_alertes_regles: int
    concordance: int  # anomalies IA confirmées par une règle
    points: list[AnomalyPoint]
