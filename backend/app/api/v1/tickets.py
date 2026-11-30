from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_password_changed, require_tecnico
from app.db.session import get_db
from app.models.domain import User
from app.schemas.ticket import (
    TicketAsignacion,
    TicketCreate,
    TicketPage,
    TicketRead,
    TicketUpdate,
)
from app.services import ticket as ticket_service

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.get("", response_model=TicketPage)
def list_tickets(
    db: Session = Depends(get_db),
    actor: User = Depends(require_password_changed),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> TicketPage:
    items, total = ticket_service.list_tickets(db, actor, limit, offset)
    return TicketPage(
        items=[TicketRead.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=TicketRead, status_code=status.HTTP_201_CREATED)
def create_ticket(
    data: TicketCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_password_changed),
) -> TicketRead:
    ticket = ticket_service.create_ticket(db, actor, data)
    return TicketRead.model_validate(ticket)


@router.get("/{ticket_id}", response_model=TicketRead)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_password_changed),
) -> TicketRead:
    ticket = ticket_service.get_ticket(db, actor, ticket_id)
    return TicketRead.model_validate(ticket)


@router.patch("/{ticket_id}", response_model=TicketRead)
def change_estado(
    ticket_id: int,
    data: TicketUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_tecnico),
) -> TicketRead:
    ticket = ticket_service.change_estado(db, actor, ticket_id, data.estado)
    return TicketRead.model_validate(ticket)


@router.patch("/{ticket_id}/asignacion", response_model=TicketRead)
def assign_ticket(
    ticket_id: int,
    data: TicketAsignacion,
    db: Session = Depends(get_db),
    actor: User = Depends(require_tecnico),
) -> TicketRead:
    ticket = ticket_service.assign_ticket(db, actor, ticket_id, data.asignado_a)
    return TicketRead.model_validate(ticket)
