from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.domain import TicketComment


def add(db: Session, comment: TicketComment) -> TicketComment:
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


def list_for_ticket(
    db: Session,
    ticket_id: int,
    limit: int,
    offset: int,
) -> tuple[list[TicketComment], int]:
    filtro = TicketComment.ticket_id == ticket_id
    total = (
        db.scalar(select(func.count()).select_from(TicketComment).where(filtro)) or 0
    )
    rows = (
        db.scalars(
            select(TicketComment)
            .where(filtro)
            .options(joinedload(TicketComment.autor))
            .order_by(TicketComment.created_at, TicketComment.id)
            .limit(limit)
            .offset(offset)
        )
        .unique()
        .all()
    )
    return list(rows), total
