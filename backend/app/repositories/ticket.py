from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.domain import Ticket, TicketEvent


def get_for_actor(
    db: Session,
    ticket_id: int,
    *,
    creado_por: int | None,
) -> Ticket | None:
    statement = select(Ticket).where(Ticket.id == ticket_id)
    if creado_por is not None:
        statement = statement.where(Ticket.creado_por == creado_por)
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
    limit: int,
    offset: int,
) -> tuple[list[Ticket], int]:
    filters = []
    if creado_por is not None:
        filters.append(Ticket.creado_por == creado_por)
    total_query = select(func.count()).select_from(Ticket)
    rows_query = select(Ticket).order_by(Ticket.created_at.desc(), Ticket.id.desc())
    if filters:
        total_query = total_query.where(*filters)
        rows_query = rows_query.where(*filters)
    total = db.scalar(total_query) or 0
    rows = db.scalars(rows_query.limit(limit).offset(offset)).all()
    return list(rows), total
