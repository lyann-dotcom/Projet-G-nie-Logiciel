from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    icao24: str
    code_regle: str
    horodatage: datetime
    valeur_observee: float
    seuil_applique: float
    criticite: str
    acquittee: bool
    message: str
