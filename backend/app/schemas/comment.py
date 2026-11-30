from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.domain import TicketComment


def _mensaje(value: str) -> str:
    limpio = value.strip()
    if not limpio:
        raise ValueError("El mensaje es obligatorio")
    return limpio


class CommentCreate(BaseModel):
    mensaje: str = Field(min_length=1, max_length=4000)

    @field_validator("mensaje")
    @classmethod
    def limpiar_mensaje(cls, value: str) -> str:
        return _mensaje(value)


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    autor_id: int
    autor_nombre: str
    mensaje: str
    created_at: datetime


def comment_to_read(comment: TicketComment) -> CommentRead:
    return CommentRead(
        id=comment.id,
        ticket_id=comment.ticket_id,
        autor_id=comment.autor_id,
        autor_nombre=comment.autor.nombre,
        mensaje=comment.mensaje,
        created_at=comment.created_at,
    )


class CommentPage(BaseModel):
    items: list[CommentRead]
    total: int
    limit: int
    offset: int
