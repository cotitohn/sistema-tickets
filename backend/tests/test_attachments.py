import os
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine.url import make_url
from test_auth import ApiSession
from test_tickets import TICKET, _cliente, _tecnico

from app.core.config import get_settings
from app.db.session import get_engine

JPEG = b"\xff\xd8\xff" + b"foto-de-prueba"
PNG = b"\x89PNG\r\n\x1a\n" + b"png"
WEBP = b"RIFF" + b"\x00\x00\x00\x00" + b"WEBP" + b"vp8"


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


@pytest.fixture
def carpeta(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(get_settings(), "attachments_dir", str(tmp_path))
    return tmp_path


def _subir(
    session: ApiSession,
    ticket_id: int,
    content: bytes,
    *,
    name: str = "foto del pasillo.jpg",
    mime: str = "image/jpeg",
    comment_id: int | None = None,
    csrf: bool = True,
) -> httpx.Response:
    headers = {"X-CSRF-Token": session.csrf_token()} if csrf else None
    data = None if comment_id is None else {"comment_id": str(comment_id)}
    return session.request(
        "POST",
        f"/api/v1/tickets/{ticket_id}/attachments",
        headers=headers,
        files={"file": (name, content, mime)},
        data=data,
    )


def test_cliente_sube_lista_y_descarga(clean_db: None, carpeta: object) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    ticket_id = bea.write("POST", "/api/v1/tickets", TICKET).json()["id"]
    created = _subir(bea, ticket_id, JPEG, name="../../secreto.jpg")
    assert created.status_code == 201
    body = created.json()
    assert body["nombre_original"] == "secreto.jpg"
    assert body["tipo_mime"] == "image/jpeg"
    assert body["comment_id"] is None
    assert body["tamano_bytes"] == len(JPEG)
    assert body["autor_nombre"] == "Bea"

    page = bea.request("GET", f"/api/v1/tickets/{ticket_id}/attachments")
    assert page.status_code == 200
    assert page.json()["total"] == 1

    download = bea.request(
        "GET",
        f"/api/v1/tickets/{ticket_id}/attachments/{body['id']}",
    )
    assert download.status_code == 200
    assert download.content == JPEG
    assert download.headers["content-type"].startswith("image/jpeg")
    names = list(carpeta.iterdir())
    assert len(names) == 1
    assert names[0].name != "secreto.jpg"
    assert names[0].read_bytes() == JPEG

    closed = tecnico.write(
        "PATCH",
        f"/api/v1/tickets/{ticket_id}",
        {"estado": "cerrado"},
    )
    assert closed.status_code == 200
    again = _subir(
        bea, ticket_id, PNG, name="otra.png", mime="application/octet-stream"
    )
    assert again.status_code == 201
    assert again.json()["tipo_mime"] == "image/png"


def test_cliente_no_ve_imagen_ajena(clean_db: None, carpeta: object) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    nora = _cliente(tecnico, "Nora", "nora@example.com")
    ticket_id = bea.write("POST", "/api/v1/tickets", TICKET).json()["id"]
    image_id = _subir(bea, ticket_id, JPEG).json()["id"]

    assert (
        nora.request("GET", f"/api/v1/tickets/{ticket_id}/attachments").status_code
        == 404
    )
    denied = _subir(nora, ticket_id, JPEG)
    assert denied.status_code == 404
    download = nora.request(
        "GET",
        f"/api/v1/tickets/{ticket_id}/attachments/{image_id}",
    )
    assert download.status_code == 404

    fetched = tecnico.request(
        "GET",
        f"/api/v1/tickets/{ticket_id}/attachments/{image_id}",
    )
    assert fetched.status_code == 200
    assert fetched.content == JPEG


def test_comentario_guarda_su_imagen(clean_db: None, carpeta: object) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    ticket_id = bea.write("POST", "/api/v1/tickets", TICKET).json()["id"]
    comment_id = bea.write(
        "POST",
        f"/api/v1/tickets/{ticket_id}/comments",
        {"mensaje": "Ahí va la foto."},
    ).json()["id"]
    created = _subir(
        bea,
        ticket_id,
        WEBP,
        name="aviso.webp",
        mime="image/webp",
        comment_id=comment_id,
    )
    assert created.status_code == 201
    assert created.json()["comment_id"] == comment_id
    assert created.json()["tipo_mime"] == "image/webp"
    missing = _subir(bea, ticket_id, JPEG, comment_id=999)
    assert missing.status_code == 404


def test_rechaza_lo_que_no_es_imagen_o_pesa_demasiado(
    clean_db: None,
    carpeta: object,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    ticket_id = bea.write("POST", "/api/v1/tickets", TICKET).json()["id"]
    rejected = _subir(
        bea, ticket_id, b"no soy una imagen", name="nota.txt", mime="text/plain"
    )
    assert rejected.status_code == 422
    monkeypatch.setattr(get_settings(), "attachment_max_bytes", 8)
    huge = _subir(bea, ticket_id, JPEG)
    assert huge.status_code == 413
    monkeypatch.setattr(get_settings(), "attachment_max_bytes", 5_242_880)
    monkeypatch.setattr(get_settings(), "attachment_max_per_ticket", 1)
    assert _subir(bea, ticket_id, JPEG).status_code == 201
    extra = _subir(bea, ticket_id, PNG, name="otra.png")
    assert extra.status_code == 409


def test_sin_sesion_o_sin_csrf(clean_db: None, carpeta: object) -> None:
    tecnico = _tecnico()
    bea = _cliente(tecnico, "Bea", "bea@example.com")
    ticket_id = bea.write("POST", "/api/v1/tickets", TICKET).json()["id"]
    anon = ApiSession()
    assert (
        anon.request("GET", f"/api/v1/tickets/{ticket_id}/attachments").status_code
        == 401
    )
    denied = _subir(bea, ticket_id, JPEG, csrf=False)
    assert denied.status_code == 403
