import enum

from sqlalchemy import Enum


class Rol(enum.StrEnum):
    tecnico = "tecnico"
    cliente = "cliente"


class EstadoTicket(enum.StrEnum):
    abierto = "abierto"
    pendiente_aprobacion = "pendiente_aprobacion"
    aprobado = "aprobado"
    en_progreso = "en_progreso"
    esperando_cliente = "esperando_cliente"
    cerrado = "cerrado"


class PrioridadTicket(enum.StrEnum):
    baja = "baja"
    media = "media"
    alta = "alta"
    urgente = "urgente"


def pg_enum(enum_cls: type[enum.Enum], name: str) -> Enum:
    return Enum(
        enum_cls,
        name=name,
        native_enum=True,
        values_callable=lambda members: [member.value for member in members],
    )


rol_enum = pg_enum(Rol, "rol_usuario")
estado_ticket_enum = pg_enum(EstadoTicket, "estado_ticket")
prioridad_ticket_enum = pg_enum(PrioridadTicket, "prioridad_ticket")
