from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_password_changed, require_tecnico
from app.db.session import get_db
from app.models.domain import User
from app.models.enums import EstadoTicket, PrioridadTicket
from app.schemas.ticket import (
    AprobacionCreate,
    AprobacionResult,
    TicketAsignacion,
    TicketCreate,
    TicketPage,
    TicketRead,
    TicketUpdate,
    ticket_to_read,
)
from app.services import ticket as ticket_service

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.get("", response_model=TicketPage)
def list_tickets(
    db: Session = Depends(get_db),
    actor: User = Depends(require_password_changed),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    estado: EstadoTicket | None = None,
    prioridad: PrioridadTicket | None = None,
    asignado_a: int | None = Query(default=None, ge=1),
    sin_asignar: bool = False,
    q: str | None = Query(default=None, max_length=200),
) -> TicketPage:
    items, total = ticket_service.list_tickets(
        db,
        actor,
        limit,
        offset,
        estado=estado,
        prioridad=prioridad,
        asignado_a=asignado_a,
        sin_asignar=sin_asignar,
        q=q,
    )
    return TicketPage(
        items=[ticket_to_read(item) for item in items],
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
    return ticket_to_read(ticket)


@router.get("/{ticket_id}", response_model=TicketRead)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_password_changed),
) -> TicketRead:
    ticket = ticket_service.get_ticket(db, actor, ticket_id)
    return ticket_to_read(ticket)


@router.patch("/{ticket_id}", response_model=TicketRead)
def change_estado(
    ticket_id: int,
    data: TicketUpdate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_tecnico),
) -> TicketRead:
    ticket = ticket_service.change_estado(db, actor, ticket_id, data.estado)
    return ticket_to_read(ticket)


@router.patch("/{ticket_id}/asignacion", response_model=TicketRead)
def assign_ticket(
    ticket_id: int,
    data: TicketAsignacion,
    db: Session = Depends(get_db),
    actor: User = Depends(require_tecnico),
) -> TicketRead:
    ticket = ticket_service.assign_ticket(db, actor, ticket_id, data.asignado_a)
    return ticket_to_read(ticket)


@router.post("/{ticket_id}/aprobacion", response_model=AprobacionResult)
def request_approval(
    ticket_id: int,
    data: AprobacionCreate,
    db: Session = Depends(get_db),
    actor: User = Depends(require_tecnico),
) -> AprobacionResult:
    ticket, sent = ticket_service.request_approval(db, actor, ticket_id, data)
    return AprobacionResult(ticket=ticket_to_read(ticket), correo_enviado=sent)


@router.post("/{ticket_id}/aprobar", response_model=TicketRead)
def approve_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    actor: User = Depends(require_password_changed),
) -> TicketRead:
    ticket = ticket_service.approve_ticket(db, actor, ticket_id)
    return ticket_to_read(ticket)
