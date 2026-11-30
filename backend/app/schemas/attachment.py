from datetime import datetime

from pydantic import BaseModel

from app.models.domain import TicketAttachment


class AttachmentRead(BaseModel):
    id: int
    ticket_id: int
    comment_id: int | None
    autor_id: int
    autor_nombre: str
    nombre_original: str
    tipo_mime: str
    tamano_bytes: int
    created_at: datetime


class AttachmentPage(BaseModel):
    items: list[AttachmentRead]
    total: int
    limit: int
    offset: int


def attachment_to_read(attachment: TicketAttachment) -> AttachmentRead:
    return AttachmentRead(
        id=attachment.id,
        ticket_id=attachment.ticket_id,
        comment_id=attachment.comment_id,
        autor_id=attachment.autor_id,
        autor_nombre=attachment.autor.nombre,
        nombre_original=attachment.nombre_original,
        tipo_mime=attachment.tipo_mime,
        tamano_bytes=attachment.tamano_bytes,
        created_at=attachment.created_at,
    )
