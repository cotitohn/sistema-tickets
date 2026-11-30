from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_password_changed
from app.db.session import get_db
from app.models.domain import User
from app.schemas.comment import CommentCreate, CommentPage, CommentRead
from app.services import comment as comment_service

router = APIRouter(prefix="/tickets/{ticket_id}/comments", tags=["comments"])


@router.get("", response_model=CommentPage)
def list_comments(
    ticket_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_password_changed),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> CommentPage:
    items, total = comment_service.list_comments(db, actor, ticket_id, limit, offset)
    return CommentPage(
        items=[CommentRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=CommentRead, status_code=status.HTTP_201_CREATED)
def create_comment(
    ticket_id: int,
    data: CommentCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_password_changed),
) -> CommentRead:
    comment = comment_service.create_comment(db, actor, ticket_id, data)
    return CommentRead.model_validate(comment)
