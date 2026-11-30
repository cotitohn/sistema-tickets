from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import EstadoTicket, PrioridadTicket


def _texto(value: str, mensaje: str) -> str:
    limpio = value.strip()
    if not limpio:
        raise ValueError(mensaje)
    return limpio


class TicketCreate(BaseModel):
    titulo: str = Field(min_length=1, max_length=200)
    descripcion: str = Field(min_length=1, max_length=8000)
    prioridad: PrioridadTicket
    categoria: str = Field(min_length=1, max_length=80)

    @field_validator("titulo")
    @classmethod
    def limpiar_titulo(cls, value: str) -> str:
        return _texto(value, "El título es obligatorio")

    @field_validator("descripcion")
    @classmethod
    def limpiar_descripcion(cls, value: str) -> str:
        return _texto(value, "La descripción es obligatoria")

    @field_validator("categoria")
    @classmethod
    def limpiar_categoria(cls, value: str) -> str:
        return _texto(value, "La categoría es obligatoria")


class TicketUpdate(BaseModel):
    estado: EstadoTicket


class TicketAsignacion(BaseModel):
    asignado_a: int | None

    @field_validator("asignado_a")
    @classmethod
    def tecnico_valido(cls, value: int | None) -> int | None:
        if value is not None and value < 1:
            raise ValueError("El técnico no es válido")
        return value


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titulo: str
    descripcion: str
    estado: EstadoTicket
    prioridad: PrioridadTicket
    categoria: str
    creado_por: int
    asignado_a: int | None
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None


class TicketPage(BaseModel):
    items: list[TicketRead]
    total: int
    limit: int
    offset: int
