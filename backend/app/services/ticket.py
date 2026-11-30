from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.models.domain import Ticket, TicketEvent, User
from app.models.enums import EstadoTicket, PrioridadTicket, Rol
from app.repositories import ticket as ticket_repository
from app.repositories import user as user_repository
from app.schemas.ticket import AprobacionCreate, TicketCreate
from app.services.mail import deliver

NOT_FOUND = "Ticket no encontrado"
USER_NOT_FOUND = "Usuario no encontrado"
INVALID_TRANSITION = "Transición de estado no permitida"
ASSIGNEE_INVALID = "Solo se puede asignar a un técnico activo"
NOT_OPEN = "Solo se puede pedir aprobación de un ticket abierto"
APPROVER_INACTIVE = "Solo se puede pedir aprobación a un usuario activo"
NOT_PENDING = "Este ticket no está pendiente de aprobación"

TRANSICIONES: dict[EstadoTicket, frozenset[EstadoTicket]] = {
    EstadoTicket.abierto: frozenset({EstadoTicket.en_progreso, EstadoTicket.cerrado}),
    EstadoTicket.pendiente_aprobacion: frozenset(),
    EstadoTicket.aprobado: frozenset({EstadoTicket.en_progreso, EstadoTicket.cerrado}),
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
    *,
    estado: EstadoTicket | None = None,
    prioridad: PrioridadTicket | None = None,
    asignado_a: int | None = None,
    sin_asignar: bool = False,
    q: str | None = None,
) -> tuple[list[Ticket], int]:
    texto = q.strip() if q else ""
    return ticket_repository.list_tickets(
        db,
        creado_por=_creado_por(actor),
        estado=estado,
        prioridad=prioridad,
        asignado_a=asignado_a,
        sin_asignar=sin_asignar,
        q=texto or None,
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


def assign_ticket(
    db: Session,
    actor: User,
    ticket_id: int,
    asignado_a: int | None,
) -> Ticket:
    ticket = ticket_repository.get_for_actor(db, ticket_id, creado_por=None)
    if ticket is None:
        raise AppError(404, NOT_FOUND)
    if asignado_a is not None:
        assignee = user_repository.get_by_id(db, asignado_a)
        if assignee is None:
            raise AppError(404, USER_NOT_FOUND)
        if assignee.rol != Rol.tecnico or not assignee.activo:
            raise AppError(409, ASSIGNEE_INVALID)
    if ticket.asignado_a == asignado_a:
        return ticket
    anterior = ticket.asignado_a
    ticket.asignado_a = asignado_a
    event = TicketEvent(
        ticket_id=ticket.id,
        actor_id=actor.id,
        tipo="asignacion",
        detalle=_detalle_asignacion(anterior, asignado_a),
    )
    return ticket_repository.save(db, ticket, event)


def request_approval(
    db: Session,
    actor: User,
    ticket_id: int,
    data: AprobacionCreate,
) -> tuple[Ticket, bool]:
    ticket = ticket_repository.get_for_actor(db, ticket_id, creado_por=None)
    if ticket is None:
        raise AppError(404, NOT_FOUND)
    if ticket.estado != EstadoTicket.abierto:
        raise AppError(409, NOT_OPEN)
    approver = user_repository.get_by_id(db, data.aprobador_id)
    if approver is None:
        raise AppError(404, USER_NOT_FOUND)
    if not approver.activo:
        raise AppError(409, APPROVER_INACTIVE)
    ticket.estado = EstadoTicket.pendiente_aprobacion
    ticket.aprobador_id = approver.id
    ticket.aprobacion_titulo = data.titulo
    ticket.aprobacion_descripcion = data.descripcion
    event = TicketEvent(
        ticket_id=ticket.id,
        actor_id=actor.id,
        tipo="solicitud_aprobacion",
        detalle=str(approver.id),
    )
    saved = ticket_repository.save(db, ticket, event)
    recipients = [approver.email]
    if saved.creador.email != approver.email:
        recipients.append(saved.creador.email)
    sent = deliver(
        recipients,
        data.titulo,
        _cuerpo_aprobacion(saved.id, data.descripcion),
    )
    return saved, sent


def approve_ticket(db: Session, actor: User, ticket_id: int) -> Ticket:
    ticket = get_ticket(db, actor, ticket_id)
    if ticket.estado != EstadoTicket.pendiente_aprobacion:
        raise AppError(409, NOT_PENDING)
    if actor.id != ticket.aprobador_id:
        raise AppError(403, "No autorizado")
    ticket.estado = EstadoTicket.aprobado
    event = TicketEvent(
        ticket_id=ticket.id,
        actor_id=actor.id,
        tipo="aprobado",
        detalle=None,
    )
    return ticket_repository.save(db, ticket, event)


def _cuerpo_aprobacion(ticket_id: int, descripcion: str) -> str:
    base = get_settings().public_base_url.rstrip("/")
    if not base:
        return descripcion
    return f"{descripcion}\n\n{base}/tickets/{ticket_id}"


def _detalle_asignacion(anterior: int | None, nuevo: int | None) -> str:
    destino = "sin asignar" if nuevo is None else str(nuevo)
    if anterior is None:
        return destino
    return f"{anterior} → {destino}"
