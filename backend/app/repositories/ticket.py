from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.domain import Ticket, TicketEvent
from app.models.enums import EstadoTicket, PrioridadTicket


def get_for_actor(
    db: Session,
    ticket_id: int,
    *,
    creado_por: int | None,
) -> Ticket | None:
    statement = (
        select(Ticket)
        .where(Ticket.id == ticket_id)
        .options(
            joinedload(Ticket.creador),
            joinedload(Ticket.asignado),
            joinedload(Ticket.aprobador),
        )
    )
    if creado_por is not None:
        statement = statement.where(
            or_(Ticket.creado_por == creado_por, Ticket.aprobador_id == creado_por)
        )
    return db.scalar(statement)


def add(db: Session, ticket: Ticket, event: TicketEvent) -> Ticket:
    db.add(ticket)
    db.flush()
    event.ticket_id = ticket.id
    db.add(event)
    db.commit()
    db.refresh(ticket)
    return ticket


def save(db: Session, ticket: Ticket, event: TicketEvent) -> Ticket:
    db.add(event)
    db.commit()
    db.refresh(ticket)
    return ticket


def list_tickets(
    db: Session,
    *,
    creado_por: int | None,
    estado: EstadoTicket | None,
    prioridad: PrioridadTicket | None,
    asignado_a: int | None,
    sin_asignar: bool,
    q: str | None,
    limit: int,
    offset: int,
) -> tuple[list[Ticket], int]:
    filters = []
    if creado_por is not None:
        filters.append(
            or_(Ticket.creado_por == creado_por, Ticket.aprobador_id == creado_por)
        )
    if estado is not None:
        filters.append(Ticket.estado == estado)
    if prioridad is not None:
        filters.append(Ticket.prioridad == prioridad)
    if sin_asignar:
        filters.append(Ticket.asignado_a.is_(None))
    elif asignado_a is not None:
        filters.append(Ticket.asignado_a == asignado_a)
    if q:
        filters.append(Ticket.titulo.ilike(_like(q), escape="\\"))
    total_query = select(func.count()).select_from(Ticket)
    rows_query = (
        select(Ticket)
        .options(
            joinedload(Ticket.creador),
            joinedload(Ticket.asignado),
            joinedload(Ticket.aprobador),
        )
        .order_by(Ticket.created_at.desc(), Ticket.id.desc())
    )
    if filters:
        total_query = total_query.where(*filters)
        rows_query = rows_query.where(*filters)
    total = db.scalar(total_query) or 0
    rows = db.scalars(rows_query.limit(limit).offset(offset)).unique().all()
    return list(rows), total


def _like(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"
