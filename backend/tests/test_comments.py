import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.engine.url import make_url
from test_auth import PASSWORD, ApiSession
from test_tickets import TICKET, _cliente, _tecnico

from app.db.session import get_engine, get_session_factory
from app.models.domain import TicketEvent
from app.schemas.comment import CommentCreate
from app.schemas.ticket import TicketAsignacion


@pytest.fixture(scope="module")
def migrated_database() -> Iterator[None]:
    raw_url = os.environ.get("DATABASE_URL", "")
    database = make_url(raw_url).database if raw_url else None
    if database != "tickets_test":
        pytest.skip("DATABASE_URL debe apuntar a la base aislada tickets_test")
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "head")
    try:
        yield
    finally:
        command.downgrade(cfg, "base")


@pytest.fixture
def clean_db(migrated_database: None) -> Iterator[None]:
    yield
    with get_engine().begin() as connection:
        connection.execute(
            text(
                "TRUNCATE TABLE users, login_attempts, tickets, "
                "ticket_comments, ticket_events, ticket_attachments "
                "RESTART IDENTITY CASCADE"
            )
        )


def test_mensaje_vacio_es_invalido() -> None:
    with pytest.raises(ValidationError):
        CommentCreate(mensaje="   ")


def test_asignacion_acepta_nulo_y_rechaza_cero() -> None:
    assert TicketAsignacion(asignado_a=None).asignado_a is None
    with pytest.raises(ValidationError):
        TicketAsignacion(asignado_a=0)


def test_cliente_comenta_en_su_ticket(clean_db: None) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    ticket_id = bea.write("POST", "/api/v1/tickets", TICKET).json()["id"]
    created = bea.write(
        "POST",
        f"/api/v1/tickets/{ticket_id}/comments",
        {"mensaje": "  Sigue sin imprimir.  "},
    )
    assert created.status_code == 201
    body = created.json()
    assert body["mensaje"] == "Sigue sin imprimir."
    assert body["autor_nombre"] == "Bea"
    assert body["ticket_id"] == ticket_id
    assert body["autor_id"] == bea.request("GET", "/api/v1/auth/me").json()["id"]

    follow = bea.write(
        "POST",
        f"/api/v1/tickets/{ticket_id}/comments",
        {"mensaje": "Ya reinicié el equipo."},
    )
    assert follow.status_code == 201
    page = bea.request(
        "GET",
        f"/api/v1/tickets/{ticket_id}/comments?limit=1&offset=1",
    )
    assert page.status_code == 200
    assert page.json()["total"] == 2
    assert page.json()["items"][0]["mensaje"] == "Ya reinicié el equipo."


def test_cliente_no_comenta_ticket_ajeno(clean_db: None) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    carlos = _cliente(tecnico, "Carlos", "carlos@example.com")
    ticket_id = bea.write("POST", "/api/v1/tickets", TICKET).json()["id"]
    denied = carlos.write(
        "POST",
        f"/api/v1/tickets/{ticket_id}/comments",
        {"mensaje": "No es mío."},
    )
    assert denied.status_code == 404
    assert denied.json()["detail"] == "Ticket no encontrado"
    listed = carlos.request("GET", f"/api/v1/tickets/{ticket_id}/comments")
    assert listed.status_code == 404
    assert listed.json()["detail"] == "Ticket no encontrado"


def test_tecnico_comenta_cualquier_ticket_incluso_cerrado(clean_db: None) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    ticket_id = bea.write("POST", "/api/v1/tickets", TICKET).json()["id"]
    closed = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}",
        {"estado": "cerrado"},
    )
    assert closed.status_code == 200
    commented = tecnico.write(
        "POST",
        f"/api/v1/tickets/{ticket_id}/comments",
        {"mensaje": "Quedó resuelto."},
    )
    assert commented.status_code == 201
    listed = bea.request("GET", f"/api/v1/tickets/{ticket_id}/comments")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["mensaje"] == "Quedó resuelto."


def test_cliente_no_asigna(clean_db: None) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    ticket_id = bea.write("POST", "/api/v1/tickets", TICKET).json()["id"]
    tecnico_id = tecnico.request("GET", "/api/v1/auth/me").json()["id"]
    denied = bea.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}/asignacion",
        {"asignado_a": tecnico_id},
    )
    assert denied.status_code == 403
    assert denied.json()["detail"] == "No autorizado"
    visible = bea.request("GET", f"/api/v1/tickets/{ticket_id}")
    assert visible.json()["asignado_a"] is None


def test_tecnico_asigna_y_puede_quitar_la_asignacion(clean_db: None) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    otro = tecnico.write(
        "POST",
        "/api/v1/users",
        {
            "nombre": "Otto",
            "email": "otto@example.com",
            "password": PASSWORD,
            "rol": "tecnico",
        },
    )
    assert otro.status_code == 201
    otto_id = otro.json()["id"]
    ticket_id = bea.write("POST", "/api/v1/tickets", TICKET).json()["id"]

    assigned = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}/asignacion",
        {"asignado_a": otto_id},
    )
    assert assigned.status_code == 200
    assert assigned.json()["asignado_a"] == otto_id
    repeated = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}/asignacion",
        {"asignado_a": otto_id},
    )
    assert repeated.status_code == 200
    assert [event.tipo for event in _events(ticket_id)] == ["creado", "asignacion"]

    cleared = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}/asignacion",
        {"asignado_a": None},
    )
    assert cleared.status_code == 200
    assert cleared.json()["asignado_a"] is None
    events = _events(ticket_id)
    assert events[-1].tipo == "asignacion"
    assert events[-1].detalle == f"{otto_id} → sin asignar"


def test_asignacion_rechaza_cliente_inactivo_e_inexistente(clean_db: None) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    ticket_id = bea.write("POST", "/api/v1/tickets", TICKET).json()["id"]
    bea_id = bea.request("GET", "/api/v1/auth/me").json()["id"]
    to_client = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}/asignacion",
        {"asignado_a": bea_id},
    )
    assert to_client.status_code == 409
    assert to_client.json()["detail"] == "Solo se puede asignar a un técnico activo"

    otto = tecnico.write(
        "POST",
        "/api/v1/users",
        {
            "nombre": "Otto",
            "email": "otto@example.com",
            "password": PASSWORD,
            "rol": "tecnico",
        },
    )
    otto_id = otto.json()["id"]
    deactivated = tecnico.write(
        "PATCH",
        f"/api/v1/users/{otto_id}",
        {"activo": False},
    )
    assert deactivated.status_code == 200
    inactive = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}/asignacion",
        {"asignado_a": otto_id},
    )
    assert inactive.status_code == 409

    missing_user = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}/asignacion",
        {"asignado_a": 999},
    )
    assert missing_user.status_code == 404
    assert missing_user.json()["detail"] == "Usuario no encontrado"
    missing_ticket = tecnico.write(
        "PATCH",
        "/api/v1/tickets/999/asignacion",
        {"asignado_a": tecnico.request("GET", "/api/v1/auth/me").json()["id"]},
    )
    assert missing_ticket.status_code == 404
    assert missing_ticket.json()["detail"] == "Ticket no encontrado"
    still = bea.request("GET", f"/api/v1/tickets/{ticket_id}")
    assert still.json()["asignado_a"] is None


def test_comentario_en_ticket_desconocido_es_404(clean_db: None) -> None:
    tecnico = _tecnico()
    missing = tecnico.write(
        "POST",
        "/api/v1/tickets/999/comments",
        {"mensaje": "Nadie."},
    )
    assert missing.status_code == 404
    assert missing.json()["detail"] == "Ticket no encontrado"


def test_sin_sesion_es_401(clean_db: None) -> None:
    session = ApiSession()
    assert session.request("GET", "/api/v1/tickets/1/comments").status_code == 401
    denied = session.write(
        "POST",
        "/api/v1/tickets/1/comments",
        {"mensaje": "Hola."},
    )
    assert denied.status_code == 401
    assigned = session.write(
        "PATCH",
        "/api/v1/tickets/1/asignacion",
        {"asignado_a": 1},
    )
    assert assigned.status_code == 401


def test_debe_cambiar_password_antes_de_comentar(clean_db: None) -> None:
    tecnico = _tecnico()
    created = tecnico.write(
        "POST",
        "/api/v1/users",
        {
            "nombre": "Bea",
            "email": "bea@example.com",
            "password": PASSWORD,
            "rol": "cliente",
        },
    )
    ticket_id = tecnico.write("POST", "/api/v1/tickets", TICKET).json()["id"]
    bea = ApiSession()
    assert bea.login("bea@example.com", PASSWORD).status_code == 200
    blocked = bea.write(
        "POST",
        f"/api/v1/tickets/{ticket_id}/comments",
        {"mensaje": "Todavía no cambié la clave."},
    )
    assert blocked.status_code == 403
    assert blocked.json()["detail"] == "Debes cambiar tu contraseña"
    assert created.status_code == 201


def _events(ticket_id: int) -> list[TicketEvent]:
    db = get_session_factory()()
    try:
        rows = db.scalars(
            select(TicketEvent)
            .where(TicketEvent.ticket_id == ticket_id)
            .order_by(TicketEvent.id)
        ).all()
        return list(rows)
    finally:
        db.close()
