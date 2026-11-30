from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.dependencies import require_password_changed
from app.db.session import get_db
from app.models.domain import User
from app.schemas.attachment import (
    AttachmentPage,
    AttachmentRead,
    attachment_to_read,
)
from app.services import attachment as attachment_service

router = APIRouter(prefix="/tickets/{ticket_id}/attachments", tags=["attachments"])


@router.get("", response_model=AttachmentPage)
def list_attachments(
    ticket_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_password_changed),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> AttachmentPage:
    items, total = attachment_service.list_attachments(
        db,
        actor,
        ticket_id,
        limit,
        offset,
    )
    return AttachmentPage(
        items=[attachment_to_read(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=AttachmentRead, status_code=status.HTTP_201_CREATED)
def create_attachment(
    ticket_id: int,
    file: UploadFile = File(),
    comment_id: int | None = Form(default=None),
    db: Session = Depends(get_db),
    actor: User = Depends(require_password_changed),
) -> AttachmentRead:
    stored = attachment_service.save_attachment(
        db,
        actor,
        ticket_id,
        file,
        comment_id,
    )
    return attachment_to_read(stored)


@router.get("/{attachment_id}")
def download_attachment(
    ticket_id: int,
    attachment_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_password_changed),
) -> FileResponse:
    path = attachment_service.open_attachment(db, actor, ticket_id, attachment_id)
    return FileResponse(
        path,
        media_type=_media_type(path.name),
        filename=path.name,
        content_disposition_type="inline",
        headers={
            "Cache-Control": "private",
            "X-Content-Type-Options": "nosniff",
        },
    )


def _media_type(stored_name: str) -> str:
    if stored_name.endswith(".png"):
        return "image/png"
    if stored_name.endswith(".webp"):
        return "image/webp"
    return "image/jpeg"
