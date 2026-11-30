from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.domain import Ticket, TicketEvent, User
from app.models.enums import EstadoTicket, Rol
from app.repositories import ticket as ticket_repository
from app.schemas.ticket import TicketCreate

NOT_FOUND = "Ticket no encontrado"
INVALID_TRANSITION = "Transición de estado no permitida"

TRANSICIONES: dict[EstadoTicket, frozenset[EstadoTicket]] = {
    EstadoTicket.abierto: frozenset({EstadoTicket.en_progreso, EstadoTicket.cerrado}),
    EstadoTicket.en_progreso: frozenset(
        {EstadoTicket.esperando_cliente, EstadoTicket.cerrado}
    ),
    EstadoTicket.esperando_cliente: frozenset(
        {EstadoTicket.en_progreso, EstadoTicket.cerrado}
    ),
    EstadoTicket.cerrado: frozenset(),
}


def _creado_por(actor: User) -> int | None:
    if actor.rol == Rol.cliente:
        return actor.id
    return None


def create_ticket(db: Session, actor: User, data: TicketCreate) -> Ticket:
    ticket = Ticket(
        titulo=data.titulo,
        descripcion=data.descripcion,
        estado=EstadoTicket.abierto,
        prioridad=data.prioridad,
        categoria=data.categoria,
        creado_por=actor.id,
        asignado_a=None,
    )
    event = TicketEvent(
        actor_id=actor.id,
        tipo="creado",
        detalle=None,
    )
    return ticket_repository.add(db, ticket, event)


def get_ticket(db: Session, actor: User, ticket_id: int) -> Ticket:
    ticket = ticket_repository.get_for_actor(
        db,
        ticket_id,
        creado_por=_creado_por(actor),
    )
    if ticket is None:
        raise AppError(404, NOT_FOUND)
    return ticket


def list_tickets(
    db: Session,
    actor: User,
    limit: int,
    offset: int,
) -> tuple[list[Ticket], int]:
    return ticket_repository.list_tickets(
        db,
        creado_por=_creado_por(actor),
        limit=limit,
        offset=offset,
    )


def change_estado(
    db: Session,
    actor: User,
    ticket_id: int,
    estado: EstadoTicket,
) -> Ticket:
    ticket = ticket_repository.get_for_actor(db, ticket_id, creado_por=None)
    if ticket is None:
        raise AppError(404, NOT_FOUND)
    if estado not in TRANSICIONES[ticket.estado]:
        raise AppError(409, INVALID_TRANSITION)
    anterior = ticket.estado
    ticket.estado = estado
    if estado == EstadoTicket.cerrado:
        ticket.closed_at = datetime.now(UTC)
    event = TicketEvent(
        ticket_id=ticket.id,
        actor_id=actor.id,
        tipo="cambio_estado",
        detalle=f"{anterior.value} → {estado.value}",
    )
    return ticket_repository.save(db, ticket, event)
