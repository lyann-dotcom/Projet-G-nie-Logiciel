from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_superviseur
from app.models import User
from app.schemas import RoleUpdate, UserListResponse, UserOut

router = APIRouter(prefix="/users", tags=["Utilisateurs"])


def _get_user_or_404(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable"
        )
    return user


@router.get(
    "",
    response_model=UserListResponse,
    summary="Lister les utilisateurs",
    description="Réservé au superviseur. Triés du plus récent au plus ancien.",
)
def list_users(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_superviseur),
):
    total = db.scalar(select(func.count()).select_from(User))
    items = db.scalars(
        select(User).order_by(User.created_at.desc()).offset(offset).limit(limit)
    ).all()
    return UserListResponse(items=items, total=total, limit=limit, offset=offset)


@router.patch(
    "/{user_id}/role",
    response_model=UserOut,
    summary="Changer le rôle d'un utilisateur",
    description="Réservé au superviseur. Un superviseur ne peut pas modifier "
    "son propre rôle.",
)
def update_role(
    user_id: int,
    payload: RoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_superviseur),
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vous ne pouvez pas modifier votre propre rôle",
        )
    user = _get_user_or_404(db, user_id)
    user.role = payload.role
    db.commit()
    db.refresh(user)
    return user


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Supprimer un utilisateur",
    description="Réservé au superviseur. Un superviseur ne peut pas supprimer "
    "son propre compte.",
)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_superviseur),
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vous ne pouvez pas supprimer votre propre compte",
        )
    user = _get_user_or_404(db, user_id)
    db.delete(user)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
