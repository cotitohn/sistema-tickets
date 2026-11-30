from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_tecnico
from app.db.session import get_db
from app.schemas.user import UserCreate, UserPage, UserRead, UserUpdate
from app.services import user as user_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=UserPage)
def list_users(
    db: Session = Depends(get_db),
    _: object = Depends(require_tecnico),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> UserPage:
    items, total = user_service.list_users(db, limit, offset)
    return UserPage(
        items=[UserRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    _: object = Depends(require_tecnico),
) -> UserRead:
    user = user_service.create_user(db, data, debe_cambiar_password=True)
    return UserRead.model_validate(user)


@router.patch("/{user_id}", response_model=UserRead)
def update_user(
    user_id: int,
    data: UserUpdate,
    db: Session = Depends(get_db),
    _: object = Depends(require_tecnico),
) -> UserRead:
    user = user_service.update_user(db, user_id, data)
    return UserRead.model_validate(user)
