import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine.url import make_url
from test_auth import ApiSession
from test_tickets import TICKET, _cliente, _tecnico

from app.db.session import get_engine
from app.services.mail import deliver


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
                "TRUNCATE TABLE users, login_attempts, tickets, ticket_attachments, "
                "ticket_comments, ticket_events RESTART IDENTITY CASCADE"
            )
        )


def test_cliente_no_pide_aprobacion(clean_db: None) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    created = bea.write("POST", "/api/v1/tickets", TICKET)
    ticket_id = created.json()["id"]
    response = bea.write(
        "POST",
        f"/api/v1/tickets/{ticket_id}/aprobacion",
        _solicitud(tecnico),
    )
    assert response.status_code == 403


def test_aprobador_ajeno_ve_y_aprueba(clean_db: None, monkeypatch) -> None:
    enviados: list[tuple[list[str], str, str]] = []

    def fake_deliver(recipients: list[str], subject: str, body: str) -> bool:
        enviados.append((recipients, subject, body))
        return True

    monkeypatch.setattr("app.services.ticket.deliver", fake_deliver)
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    leo = _cliente(tecnico, "Leo", "leo@example.com")
    created = bea.write("POST", "/api/v1/tickets", TICKET)
    ticket_id = created.json()["id"]
    leo_id = leo.request("GET", "/api/v1/auth/me").json()["id"]

    hidden = leo.request("GET", f"/api/v1/tickets/{ticket_id}")
    assert hidden.status_code == 404

    requested = tecnico.write(
        "POST",
        f"/api/v1/tickets/{ticket_id}/aprobacion",
        {
            "aprobador_id": leo_id,
            "titulo": "El ticket #1 necesita aprobación",
            "descripcion": (
                "Puede ver más detalles del ticket en el apartado Detalle del ticket."
            ),
        },
    )
    assert requested.status_code == 200
    body = requested.json()
    assert body["correo_enviado"] is True
    assert body["ticket"]["estado"] == "pendiente_aprobacion"
    assert body["ticket"]["aprobador_id"] == leo_id
    assert enviados[0][0] == ["leo@example.com", "bea@example.com"]

    visible = leo.request("GET", f"/api/v1/tickets/{ticket_id}")
    assert visible.status_code == 200
    listed = leo.request("GET", "/api/v1/tickets")
    assert listed.json()["total"] == 1

    stranger = _cliente(tecnico, "Nora", "nora@example.com")
    assert stranger.request("GET", f"/api/v1/tickets/{ticket_id}").status_code == 404
    assert bea.write("POST", f"/api/v1/tickets/{ticket_id}/aprobar").status_code == 403
    blocked = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}",
        {"estado": "en_progreso"},
    )
    assert blocked.status_code == 409

    approved = leo.write("POST", f"/api/v1/tickets/{ticket_id}/aprobar")
    assert approved.status_code == 200
    assert approved.json()["estado"] == "aprobado"
    started = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}",
        {"estado": "en_progreso"},
    )
    assert started.status_code == 200
    assert started.json()["estado"] == "en_progreso"


def test_sin_smtp_la_solicitud_queda_registrada(clean_db: None) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    created = bea.write("POST", "/api/v1/tickets", TICKET)
    ticket_id = created.json()["id"]
    me = tecnico.request("GET", "/api/v1/auth/me")
    response = tecnico.write(
        "POST",
        f"/api/v1/tickets/{ticket_id}/aprobacion",
        _solicitud_id(me.json()["id"]),
    )
    assert response.status_code == 200
    assert response.json()["correo_enviado"] is False
    assert response.json()["ticket"]["estado"] == "pendiente_aprobacion"
    assert deliver(["nadie@example.com"], "asunto", "cuerpo") is False


def test_ticket_que_no_esta_abierto_no_pide_aprobacion(clean_db: None) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    created = bea.write("POST", "/api/v1/tickets", TICKET)
    ticket_id = created.json()["id"]
    closed = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}",
        {"estado": "cerrado"},
    )
    assert closed.status_code == 200
    response = tecnico.write(
        "POST",
        f"/api/v1/tickets/{ticket_id}/aprobacion",
        _solicitud_id(bea.request("GET", "/api/v1/auth/me").json()["id"]),
    )
    assert response.status_code == 409


def _solicitud(session: ApiSession) -> dict[str, object]:
    user_id = session.request("GET", "/api/v1/auth/me").json()["id"]
    return _solicitud_id(user_id)


def _solicitud_id(user_id: int) -> dict[str, object]:
    return {
        "aprobador_id": user_id,
        "titulo": "El ticket necesita aprobación",
        "descripcion": (
            "Puede ver más detalles del ticket en el apartado Detalle del ticket."
        ),
    }
