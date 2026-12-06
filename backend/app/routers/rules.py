from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status

from app import fake_alerts
from app.deps import get_current_user, require_superviseur
from app.models import User
from app.schemas_alerts import RuleOut, RuleUpdate

router = APIRouter(prefix="/rules", tags=["Règles métier"])


def _get_rule_or_404(rule_id: str) -> dict:
    rule = fake_alerts.get_rule(rule_id)
    if rule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Règle introuvable"
        )
    return rule


@router.get(
    "",
    response_model=list[RuleOut],
    summary="Lister les règles métier (R1 à R5)",
)
def list_rules(_: User = Depends(get_current_user)):
    return fake_alerts.RULES


@router.get(
    "/{rule_id}",
    response_model=RuleOut,
    summary="Détail d'une règle",
)
def get_rule(rule_id: str, _: User = Depends(get_current_user)):
    return _get_rule_or_404(rule_id)


@router.put(
    "/{rule_id}",
    response_model=RuleOut,
    summary="Modifier le seuil ou l'activation d'une règle",
    description="Réservé au superviseur. Les champs threshold et enabled sont "
    "facultatifs : on envoie uniquement ce qu'on modifie. Le seuil doit être "
    "strictement positif.",
)
def update_rule(
    rule_id: str,
    payload: RuleUpdate,
    _: User = Depends(require_superviseur),
):
    rule = _get_rule_or_404(rule_id)
    if payload.threshold is None and payload.enabled is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Indiquez threshold et/ou enabled",
        )
    if payload.threshold is not None:
        rule["threshold"] = payload.threshold
    if payload.enabled is not None:
        rule["enabled"] = payload.enabled
    rule["updated_at"] = datetime.now(timezone.utc)
    return rule
