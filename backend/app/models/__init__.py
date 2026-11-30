"""Modelos SQLAlchemy del dominio.

Alembic importa este paquete para registrar las tablas en Base.metadata.
"""

from app.models.domain import Ticket, TicketComment, TicketEvent, User
from app.models.enums import EstadoTicket, PrioridadTicket, Rol

__all__ = [
    "EstadoTicket",
    "PrioridadTicket",
    "Rol",
    "Ticket",
    "TicketComment",
    "TicketEvent",
    "User",
]
