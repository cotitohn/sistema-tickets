from sqlalchemy.orm import Session

from app.models.domain import TicketComment, User
from app.repositories import comment as comment_repository
from app.schemas.comment import CommentCreate
from app.services import ticket as ticket_service


def create_comment(
    db: Session,
    actor: User,
    ticket_id: int,
    data: CommentCreate,
) -> TicketComment:
    ticket_service.get_ticket(db, actor, ticket_id)
    comment = TicketComment(
        ticket_id=ticket_id,
        autor_id=actor.id,
        mensaje=data.mensaje,
    )
    return comment_repository.add(db, comment)


def list_comments(
    db: Session,
    actor: User,
    ticket_id: int,
    limit: int,
    offset: int,
) -> tuple[list[TicketComment], int]:
    ticket_service.get_ticket(db, actor, ticket_id)
    return comment_repository.list_for_ticket(db, ticket_id, limit, offset)
