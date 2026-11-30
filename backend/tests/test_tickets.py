import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.engine.url import make_url
from test_auth import OTHER_PASSWORD, PASSWORD, ApiSession

from app.cli import main
from app.db.session import get_engine, get_session_factory
from app.models.domain import TicketEvent
from app.schemas.ticket import TicketCreate

TICKET = {
    "titulo": "No imprime",
    "descripcion": "La impresora del pasillo no responde.",
    "prioridad": "alta",
    "categoria": "hardware",
}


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


def test_alta_rechaza_titulo_vacio() -> None:
    with pytest.raises(ValidationError):
        TicketCreate(
            titulo="   ",
            descripcion="Falla el monitor",
            prioridad="media",
            categoria="hardware",
        )


def test_cliente_crea_y_ve_solo_los_suyos(clean_db: None) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    created = bea.write("POST", "/api/v1/tickets", TICKET)
    assert created.status_code == 201
    body = created.json()
    assert body["estado"] == "abierto"
    assert body["asignado_a"] is None
    assert body["closed_at"] is None
    assert body["titulo"] == "No imprime"
    assert body["creador_nombre"] == "Bea"
    assert body["asignado_nombre"] is None
    assert "password" not in body

    listed = bea.request("GET", "/api/v1/tickets")
    assert listed.status_code == 200
    page = listed.json()
    assert page["total"] == 1
    assert page["items"][0]["id"] == body["id"]
    detail = bea.request("GET", f"/api/v1/tickets/{body['id']}")
    assert detail.status_code == 200
    assert detail.json()["creado_por"] == body["creado_por"]

    events = _events(body["id"])
    assert [event.tipo for event in events] == ["creado"]


def test_cliente_no_ve_ticket_ajeno(clean_db: None) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    carlos = _cliente(tecnico, "Carlos", "carlos@example.com")
    created = bea.write("POST", "/api/v1/tickets", TICKET)
    ticket_id = created.json()["id"]

    missing = carlos.request("GET", f"/api/v1/tickets/{ticket_id}")
    assert missing.status_code == 404
    assert missing.json()["detail"] == "Ticket no encontrado"
    listed = carlos.request("GET", "/api/v1/tickets")
    assert listed.status_code == 200
    assert listed.json()["total"] == 0
    assert listed.json()["items"] == []


def test_cliente_no_cambia_estado(clean_db: None) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    created = bea.write("POST", "/api/v1/tickets", TICKET)
    ticket_id = created.json()["id"]
    denied = bea.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}",
        {"estado": "cerrado"},
    )
    assert denied.status_code == 403
    assert denied.json()["detail"] == "No autorizado"
    still_open = bea.request("GET", f"/api/v1/tickets/{ticket_id}")
    assert still_open.json()["estado"] == "abierto"
    assert still_open.json()["closed_at"] is None


def test_tecnico_ve_y_cierra_cualquier_ticket(clean_db: None) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    created = bea.write("POST", "/api/v1/tickets", TICKET)
    ticket_id = created.json()["id"]

    visible = tecnico.request("GET", f"/api/v1/tickets/{ticket_id}")
    assert visible.status_code == 200
    listed = tecnico.request("GET", "/api/v1/tickets")
    assert listed.json()["total"] == 1

    closed = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}",
        {"estado": "cerrado"},
    )
    assert closed.status_code == 200
    assert closed.json()["estado"] == "cerrado"
    assert closed.json()["closed_at"] is not None

    events = _events(ticket_id)
    assert [event.tipo for event in events] == ["creado", "cambio_estado"]
    assert events[1].detalle == "abierto → cerrado"
    assert events[1].actor_id != created.json()["creado_por"]


def test_transicion_invalida_es_409(clean_db: None) -> None:
    tecnico = _tecnico()
    created = tecnico.write("POST", "/api/v1/tickets", TICKET)
    ticket_id = created.json()["id"]
    skipped = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}",
        {"estado": "esperando_cliente"},
    )
    assert skipped.status_code == 409
    closed = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}",
        {"estado": "cerrado"},
    )
    assert closed.status_code == 200
    reopened = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}",
        {"estado": "en_progreso"},
    )
    assert reopened.status_code == 409
    assert reopened.json()["detail"] == "Transición de estado no permitida"


def test_ticket_desconocido_es_404(clean_db: None) -> None:
    tecnico = _tecnico()
    missing = tecnico.request("GET", "/api/v1/tickets/999")
    assert missing.status_code == 404
    assert missing.json()["detail"] == "Ticket no encontrado"


def test_sin_sesion_es_401(clean_db: None) -> None:
    session = ApiSession()
    assert session.request("GET", "/api/v1/tickets").status_code == 401
    assert session.request("GET", "/api/v1/tickets/1").status_code == 401
    denied = session.write("POST", "/api/v1/tickets", TICKET)
    assert denied.status_code == 401


def test_debe_cambiar_password_antes_de_crear(clean_db: None) -> None:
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
    assert created.status_code == 201
    bea = ApiSession()
    assert bea.login("bea@example.com", PASSWORD).status_code == 200
    blocked = bea.write("POST", "/api/v1/tickets", TICKET)
    assert blocked.status_code == 403
    assert blocked.json()["detail"] == "Debes cambiar tu contraseña"


def test_filtros_no_revelan_tickets_ajenos(clean_db: None) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    carlos = _cliente(tecnico, "Carlos", "carlos@example.com")
    bea.write("POST", "/api/v1/tickets", TICKET)
    other = {
        "titulo": "Correo lento",
        "descripcion": "El correo tarda en abrir.",
        "prioridad": "baja",
        "categoria": "software",
    }
    created = carlos.write("POST", "/api/v1/tickets", other)
    assert created.status_code == 201
    assert created.json()["creador_nombre"] == "Carlos"

    filtered = tecnico.request("GET", "/api/v1/tickets?prioridad=baja")
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["titulo"] == "Correo lento"

    hidden = bea.request("GET", "/api/v1/tickets?prioridad=baja")
    assert hidden.json()["total"] == 0
    found = tecnico.request("GET", "/api/v1/tickets?q=%25")
    assert found.json()["total"] == 0
    by_text = tecnico.request("GET", "/api/v1/tickets?q=correo")
    assert by_text.json()["total"] == 1
    unassigned = tecnico.request("GET", "/api/v1/tickets?sin_asignar=true")
    assert unassigned.json()["total"] == 2


def _tecnico() -> ApiSession:
    assert (
        main(
            [
                "create-tecnico",
                "--nombre",
                "Ada",
                "--email",
                "ada@example.com",
                "--password",
                PASSWORD,
            ]
        )
        == 0
    )
    session = ApiSession()
    assert session.login("ada@example.com", PASSWORD).status_code == 200
    return session


def _cliente(tecnico: ApiSession, nombre: str, email: str) -> ApiSession:
    created = tecnico.write(
        "POST",
        "/api/v1/users",
        {
            "nombre": nombre,
            "email": email,
            "password": PASSWORD,
            "rol": "cliente",
        },
    )
    assert created.status_code == 201
    session = ApiSession()
    assert session.login(email, PASSWORD).status_code == 200
    changed = session.write(
        "POST",
        "/api/v1/auth/change-password",
        {"current_password": PASSWORD, "new_password": OTHER_PASSWORD},
    )
    assert changed.status_code == 204
    return session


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
