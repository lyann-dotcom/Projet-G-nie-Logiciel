from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class RuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    nom: str
    description: str
    seuil: float
    unite: str
    actif: bool


class RuleUpdate(BaseModel):
    seuil: float | None = Field(default=None, gt=0)
    actif: bool | None = None
