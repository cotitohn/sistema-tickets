from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.domain import Ticket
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


class AprobacionCreate(BaseModel):
    aprobador_id: int = Field(ge=1)
    titulo: str = Field(min_length=1, max_length=200)
    descripcion: str = Field(min_length=1, max_length=4000)

    @field_validator("titulo")
    @classmethod
    def limpiar_titulo(cls, value: str) -> str:
        return _texto(value, "El título es obligatorio")

    @field_validator("descripcion")
    @classmethod
    def limpiar_descripcion(cls, value: str) -> str:
        return _texto(value, "La descripción es obligatoria")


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
    aprobador_id: int | None
    aprobacion_titulo: str | None
    aprobacion_descripcion: str | None
    creador_nombre: str
    asignado_nombre: str | None
    aprobador_nombre: str | None
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None


class AprobacionResult(BaseModel):
    ticket: TicketRead
    correo_enviado: bool


class TicketPage(BaseModel):
    items: list[TicketRead]
    total: int
    limit: int
    offset: int


def ticket_to_read(ticket: Ticket) -> TicketRead:
    asignado = ticket.asignado.nombre if ticket.asignado is not None else None
    aprobador = ticket.aprobador.nombre if ticket.aprobador is not None else None
    return TicketRead(
        id=ticket.id,
        titulo=ticket.titulo,
        descripcion=ticket.descripcion,
        estado=ticket.estado,
        prioridad=ticket.prioridad,
        categoria=ticket.categoria,
        creado_por=ticket.creado_por,
        asignado_a=ticket.asignado_a,
        aprobador_id=ticket.aprobador_id,
        aprobacion_titulo=ticket.aprobacion_titulo,
        aprobacion_descripcion=ticket.aprobacion_descripcion,
        creador_nombre=ticket.creador.nombre,
        asignado_nombre=asignado,
        aprobador_nombre=aprobador,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
        closed_at=ticket.closed_at,
    )
