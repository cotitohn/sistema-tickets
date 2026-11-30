"""Modelos SQLAlchemy del dominio.

Alembic importa este paquete para registrar las tablas en Base.metadata.
"""

from app.models.domain import Ticket, TicketAttachment, TicketComment, TicketEvent, User
from app.models.enums import EstadoTicket, PrioridadTicket, Rol
from app.models.login_attempt import LoginAttempt

__all__ = [
    "EstadoTicket",
    "LoginAttempt",
    "PrioridadTicket",
    "Rol",
    "Ticket",
    "TicketAttachment",
    "TicketComment",
    "TicketEvent",
    "User",
]
