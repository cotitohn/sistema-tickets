from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.domain import TicketAttachment, TicketComment


def add(db: Session, attachment: TicketAttachment) -> TicketAttachment:
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment


def get_for_ticket(
    db: Session,
    ticket_id: int,
    attachment_id: int,
) -> TicketAttachment | None:
    return db.scalar(
        select(TicketAttachment)
        .where(
            TicketAttachment.id == attachment_id,
            TicketAttachment.ticket_id == ticket_id,
        )
        .options(joinedload(TicketAttachment.autor))
    )


def list_for_ticket(
    db: Session,
    ticket_id: int,
    limit: int,
    offset: int,
) -> tuple[list[TicketAttachment], int]:
    filtro = TicketAttachment.ticket_id == ticket_id
    total = (
        db.scalar(select(func.count()).select_from(TicketAttachment).where(filtro)) or 0
    )
    rows = (
        db.scalars(
            select(TicketAttachment)
            .where(filtro)
            .options(joinedload(TicketAttachment.autor))
            .order_by(TicketAttachment.created_at, TicketAttachment.id)
            .limit(limit)
            .offset(offset)
        )
        .unique()
        .all()
    )
    return list(rows), total


def count_for_ticket(db: Session, ticket_id: int) -> int:
    total = db.scalar(
        select(func.count())
        .select_from(TicketAttachment)
        .where(
            TicketAttachment.ticket_id == ticket_id,
            TicketAttachment.comment_id.is_(None),
        )
    )
    return total or 0


def count_for_comment(db: Session, comment_id: int) -> int:
    total = db.scalar(
        select(func.count())
        .select_from(TicketAttachment)
        .where(TicketAttachment.comment_id == comment_id)
    )
    return total or 0


def comment_on_ticket(
    db: Session,
    ticket_id: int,
    comment_id: int,
) -> TicketComment | None:
    return db.scalar(
        select(TicketComment).where(
            TicketComment.id == comment_id,
            TicketComment.ticket_id == ticket_id,
        )
    )
