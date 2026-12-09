from fastapi import APIRouter, Depends

from app.api.deps import get_rule_service, require_supervisor
from app.models import BusinessRule
from app.schemas.rule import RuleOut, RuleUpdate
from app.services import RuleService

router = APIRouter(prefix="/rules", tags=["Règles métier"], dependencies=[Depends(require_supervisor)])


@router.get("", response_model=list[RuleOut])
def list_rules(service: RuleService = Depends(get_rule_service)) -> list[BusinessRule]:
    return service.list()


@router.put("/{code}", response_model=RuleOut)
def update_rule(
    code: str, payload: RuleUpdate, service: RuleService = Depends(get_rule_service)
) -> BusinessRule:
    return service.update(code, payload)
