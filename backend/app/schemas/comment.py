from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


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
    mensaje: str
    created_at: datetime


class CommentPage(BaseModel):
    items: list[CommentRead]
    total: int
    limit: int
    offset: int
