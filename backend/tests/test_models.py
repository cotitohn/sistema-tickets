from sqlalchemy import CheckConstraint, DateTime, Text
from sqlalchemy.orm import configure_mappers

import app.models  # noqa: F401
from app.db.base import Base
from app.models import (
    EstadoTicket,
    PrioridadTicket,
    Rol,
    Ticket,
    TicketAttachment,
    TicketComment,
    TicketEvent,
    User,
)


def test_tablas_del_dominio() -> None:
    assert set(Base.metadata.tables) == {
        "users",
        "tickets",
        "ticket_comments",
        "ticket_events",
        "ticket_attachments",
        "login_attempts",
    }
    attempts = Base.metadata.tables["login_attempts"]
    assert attempts.c.subject.primary_key
    assert attempts.c.subject.type.length == 320
    assert attempts.c.locked_until.nullable is True
    for name in ("users", "tickets", "ticket_comments", "ticket_events"):
        column = Base.metadata.tables[name].c.id
        assert column.primary_key
        assert column.identity is not None


def test_users_columnas_y_restricciones() -> None:
    users = Base.metadata.tables["users"]
    columns = users.c

    assert columns.nombre.type.length == 120
    assert columns.email.type.length == 254
    assert columns.password_hash.type.length == 255
    assert columns.email.nullable is False
    assert columns.activo.nullable is False
    assert columns.debe_cambiar_password.nullable is False
    assert columns.created_at.type.timezone is True
    assert [column.name for column in users.primary_key] == ["id"]
    assert users.primary_key.name == "pk_users"

    assert "uq_users_email" in {constraint.name for constraint in users.constraints}

    checks = [item for item in users.constraints if isinstance(item, CheckConstraint)]
    assert [item.name for item in checks] == ["ck_users_email_lowercase"]
    assert "lower(email)" in str(checks[0].sqltext)


def test_enums_del_dominio() -> None:
    assert [item.value for item in Rol] == ["tecnico", "cliente"]
    assert [item.value for item in EstadoTicket] == [
        "abierto",
        "pendiente_aprobacion",
        "aprobado",
        "en_progreso",
        "esperando_cliente",
        "cerrado",
    ]
    assert [item.value for item in PrioridadTicket] == [
        "baja",
        "media",
        "alta",
        "urgente",
    ]
    assert list(User.__table__.c.rol.type.enums) == ["tecnico", "cliente"]
    assert list(Ticket.__table__.c.estado.type.enums) == [
        "abierto",
        "pendiente_aprobacion",
        "aprobado",
        "en_progreso",
        "esperando_cliente",
        "cerrado",
    ]
    assert list(Ticket.__table__.c.prioridad.type.enums) == [
        "baja",
        "media",
        "alta",
        "urgente",
    ]
    assert User.__table__.c.rol.type.name == "rol_usuario"
    assert Ticket.__table__.c.estado.type.name == "estado_ticket"
    assert Ticket.__table__.c.prioridad.type.name == "prioridad_ticket"


def test_tickets_indices_y_claves() -> None:
    tickets = Ticket.__table__

    assert tickets.c.titulo.type.length == 200
    assert tickets.c.categoria.type.length == 80
    assert isinstance(tickets.c.descripcion.type, Text)
    assert isinstance(tickets.c.created_at.type, DateTime)
    assert tickets.c.created_at.type.timezone is True
    assert tickets.c.updated_at.type.timezone is True
    assert tickets.c.closed_at.type.timezone is True
    assert tickets.c.asignado_a.nullable is True
    assert tickets.c.closed_at.nullable is True
    assert tickets.c.creado_por.nullable is False
    assert tickets.c.prioridad.nullable is False

    assert {index.name for index in tickets.indexes} == {
        "ix_tickets_creado_por",
        "ix_tickets_estado",
        "ix_tickets_asignado_a",
        "ix_tickets_aprobador_id",
    }

    creado_por = next(iter(tickets.c.creado_por.foreign_keys))
    asignado_a = next(iter(tickets.c.asignado_a.foreign_keys))
    assert creado_por.column.table.name == "users"
    assert asignado_a.column.table.name == "users"
    assert creado_por.ondelete == "RESTRICT"
    assert asignado_a.ondelete == "RESTRICT"


def test_comentarios_y_eventos() -> None:
    comments = TicketComment.__table__
    events = TicketEvent.__table__

    assert isinstance(comments.c.mensaje.type, Text)
    assert comments.c.mensaje.nullable is False
    assert {index.name for index in comments.indexes} == {
        "ix_ticket_comments_ticket_id"
    }
    comment_ticket = next(iter(comments.c.ticket_id.foreign_keys))
    comment_autor = next(iter(comments.c.autor_id.foreign_keys))
    assert comment_ticket.column.table.name == "tickets"
    assert comment_autor.column.table.name == "users"
    assert comment_ticket.ondelete == "RESTRICT"
    assert comment_autor.ondelete == "RESTRICT"

    assert events.c.tipo.type.length == 50
    assert events.c.detalle.nullable is True
    assert isinstance(events.c.detalle.type, Text)
    assert {index.name for index in events.indexes} == {"ix_ticket_events_ticket_id"}
    event_ticket = next(iter(events.c.ticket_id.foreign_keys))
    event_actor = next(iter(events.c.actor_id.foreign_keys))
    assert event_ticket.column.table.name == "tickets"
    assert event_actor.column.table.name == "users"


def test_adjuntos() -> None:
    attachments = TicketAttachment.__table__

    assert attachments.c.nombre_original.type.length == 200
    assert attachments.c.almacenado.type.length == 64
    assert attachments.c.almacenado.nullable is False
    assert attachments.c.comment_id.nullable is True
    assert attachments.c.tamano_bytes.nullable is False
    assert {index.name for index in attachments.indexes} == {
        "ix_ticket_attachments_ticket_id",
        "ix_ticket_attachments_comment_id",
    }
    ticket = next(iter(attachments.c.ticket_id.foreign_keys))
    comment = next(iter(attachments.c.comment_id.foreign_keys))
    autor = next(iter(attachments.c.autor_id.foreign_keys))
    assert ticket.ondelete == "RESTRICT"
    assert comment.ondelete == "RESTRICT"
    assert autor.ondelete == "RESTRICT"
    assert comment.column.table.name == "ticket_comments"


def test_mappers_resuelven_relaciones() -> None:
    configure_mappers()

    assert User.tickets_creados.property.mapper.class_ is Ticket
    assert User.tickets_asignados.property.mapper.class_ is Ticket
    assert Ticket.creador.property.mapper.class_ is User
    assert Ticket.asignado.property.mapper.class_ is User
    assert TicketComment.ticket.property.mapper.class_ is Ticket
    assert TicketComment.autor.property.mapper.class_ is User
    assert TicketEvent.ticket.property.mapper.class_ is Ticket
    assert TicketEvent.actor.property.mapper.class_ is User
    assert TicketAttachment.ticket.property.mapper.class_ is Ticket
    assert TicketAttachment.autor.property.mapper.class_ is User
    assert TicketAttachment.comentario.property.mapper.class_ is TicketComment
