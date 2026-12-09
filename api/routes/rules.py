from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.deps import get_current_user, get_db, require_superviseur
from api.schemas import RuleOut, RuleUpdate
from database.models import Rule, User

router = APIRouter(prefix="/rules", tags=["Règles métier"])


def _get_rule_or_404(db: Session, rule_id: str) -> Rule:
    rule = db.get(Rule, rule_id.strip().upper())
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
def list_rules(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.scalars(select(Rule).order_by(Rule.id)).all()


@router.get("/{rule_id}", response_model=RuleOut, summary="Détail d'une règle")
def get_rule(
    rule_id: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)
):
    return _get_rule_or_404(db, rule_id)


@router.put(
    "/{rule_id}",
    response_model=RuleOut,
    summary="Modifier le seuil d'une règle",
    description="Réservé au superviseur. Le seuil doit être strictement positif. Le moteur "
    "de règles relit les seuils à chaque cycle : le nouveau seuil s'applique aux "
    "prochaines évaluations.",
)
def update_rule(
    rule_id: str,
    payload: RuleUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_superviseur),
):
    rule = _get_rule_or_404(db, rule_id)
    rule.threshold = payload.threshold
    db.commit()
    db.refresh(rule)
    return rule
