import os
from collections.abc import Iterator

import anyio
import httpx
import pytest
from alembic import command
from alembic.config import Config
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.engine.url import make_url

from app.cli import main
from app.core.security import hash_password, verify_password
from app.db.session import get_engine, get_session_factory
from app.main import app
from app.models.enums import Rol
from app.models.login_attempt import LoginAttempt
from app.schemas.user import UserCreate

PASSWORD = "clave-segura-12"
OTHER_PASSWORD = "otra-clave-segura"


class ApiSession:
    def __init__(self) -> None:
        self.cookies: dict[str, str] = {}

    def request(
        self,
        method: str,
        path: str,
        json: dict[str, object] | None = None,
        headers: dict[str, str] | None = None,
        *,
        files: dict[str, tuple[str, bytes, str]] | None = None,
        data: dict[str, str] | None = None,
    ) -> httpx.Response:
        async def send() -> httpx.Response:
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(
                transport=transport,
                base_url="http://test",
                cookies=self.cookies,
            ) as client:
                response = await client.request(
                    method,
                    path,
                    json=json,
                    headers=headers,
                    files=files,
                    data=data,
                )
                await response.aread()
                return response

        response = anyio.run(send)
        self._store_cookies(response)
        return response

    def _store_cookies(self, response: httpx.Response) -> None:
        for header in response.headers.get_list("set-cookie"):
            name, rest = header.split("=", 1)
            value = rest.split(";", 1)[0]
            if "max-age=0" in header.lower():
                self.cookies.pop(name, None)
            else:
                self.cookies[name] = value

    def csrf_token(self) -> str:
        response = self.request("GET", "/api/v1/auth/csrf")
        assert response.status_code == 200
        token = response.json()["csrf_token"]
        assert isinstance(token, str)
        return token

    def write(
        self,
        method: str,
        path: str,
        json: dict[str, object] | None = None,
        *,
        csrf: bool = True,
    ) -> httpx.Response:
        headers = {"X-CSRF-Token": self.csrf_token()} if csrf else None
        return self.request(method, path, json=json, headers=headers)

    def login(self, email: str, password: str) -> httpx.Response:
        return self.write(
            "POST",
            "/api/v1/auth/login",
            {"email": email, "password": password},
        )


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
            text("TRUNCATE TABLE users, login_attempts RESTART IDENTITY CASCADE")
        )


def test_hash_de_contrasena() -> None:
    stored = hash_password(PASSWORD)
    assert stored.startswith("$argon2")
    assert verify_password(PASSWORD, stored)
    assert not verify_password("otra-clave-distinta", stored)


def test_alta_rechaza_contrasena_corta() -> None:
    with pytest.raises(ValidationError):
        UserCreate(
            nombre="Ana",
            email="ana@example.com",
            password="corta",
            rol=Rol.cliente,
        )


def test_login_y_cookie(clean_db: None) -> None:
    assert (
        main(
            [
                "create-tecnico",
                "--nombre",
                "Ada",
                "--email",
                "Ada@Example.com",
                "--password",
                PASSWORD,
            ]
        )
        == 0
    )
    session = ApiSession()
    response = session.login("ADA@example.com", PASSWORD)
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "ada@example.com"
    assert body["rol"] == "tecnico"
    assert body["debe_cambiar_password"] is False
    assert "password" not in body
    raw_cookies = response.headers.get_list("set-cookie")
    access = next(item for item in raw_cookies if item.startswith("access_token="))
    attributes = {part.strip().lower() for part in access.split(";")}
    assert "httponly" in attributes
    assert "samesite=lax" in attributes
    assert "secure" not in attributes
    me = session.request("GET", "/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["id"] == body["id"]


def test_credenciales_invalidas_son_genericas(clean_db: None) -> None:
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
    unknown = ApiSession().login("nadie@example.com", PASSWORD)
    wrong = ApiSession().login("ada@example.com", "clave-incorrecta-1")
    assert unknown.status_code == 401
    assert wrong.status_code == 401
    assert (
        unknown.json()["detail"] == wrong.json()["detail"] == "Credenciales inválidas"
    )


def test_usuario_inactivo_no_inicia_sesion(clean_db: None) -> None:
    session = _tecnico()
    created = session.write(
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
    user_id = created.json()["id"]
    updated = session.write("PATCH", f"/api/v1/users/{user_id}", {"activo": False})
    assert updated.status_code == 200
    denied = ApiSession().login("bea@example.com", PASSWORD)
    assert denied.status_code == 401
    assert denied.json()["detail"] == "Credenciales inválidas"


def test_bloqueo_tras_intentos_fallidos(clean_db: None) -> None:
    _tecnico()
    session = ApiSession()
    for _ in range(5):
        failed = session.login("ada@example.com", "clave-incorrecta-1")
        assert failed.status_code == 401
    blocked = session.login("ada@example.com", PASSWORD)
    assert blocked.status_code == 401
    assert blocked.json()["detail"] == "Credenciales inválidas"
    db = get_session_factory()()
    try:
        rows = list(db.scalars(select(LoginAttempt)))
        for row in rows:
            db.delete(row)
        db.commit()
    finally:
        db.close()
    restored = ApiSession().login("ada@example.com", PASSWORD)
    assert restored.status_code == 200


def test_sin_sesion_es_401(clean_db: None) -> None:
    session = ApiSession()
    assert session.request("GET", "/api/v1/auth/me").status_code == 401
    assert session.request("GET", "/api/v1/users").status_code == 401


def test_sin_csrf_es_403(clean_db: None) -> None:
    response = ApiSession().request(
        "POST",
        "/api/v1/auth/login",
        json={"email": "ada@example.com", "password": PASSWORD},
    )
    assert response.status_code == 403


def test_cliente_no_administra_usuarios(clean_db: None) -> None:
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
    assert created.json()["debe_cambiar_password"] is True
    client = ApiSession()
    logged = client.login("bea@example.com", PASSWORD)
    assert logged.status_code == 200
    blocked = client.request("GET", "/api/v1/users")
    assert blocked.status_code == 403
    assert blocked.json()["detail"] == "Debes cambiar tu contraseña"
    changed = client.write(
        "POST",
        "/api/v1/auth/change-password",
        {"current_password": PASSWORD, "new_password": OTHER_PASSWORD},
    )
    assert changed.status_code == 204
    forbidden = client.request("GET", "/api/v1/users")
    assert forbidden.status_code == 403
    assert forbidden.json()["detail"] == "No autorizado"


def test_tecnico_debe_cambiar_password_antes_de_administrar(clean_db: None) -> None:
    admin = _tecnico()
    created = admin.write(
        "POST",
        "/api/v1/users",
        {
            "nombre": "Otto",
            "email": "otto@example.com",
            "password": PASSWORD,
            "rol": "tecnico",
        },
    )
    assert created.status_code == 201
    otto = ApiSession()
    assert otto.login("otto@example.com", PASSWORD).status_code == 200
    denied = otto.request("GET", "/api/v1/users")
    assert denied.status_code == 403
    assert (
        otto.write(
            "POST",
            "/api/v1/auth/change-password",
            {"current_password": PASSWORD, "new_password": OTHER_PASSWORD},
        ).status_code
        == 204
    )
    listed = otto.request("GET", "/api/v1/users")
    assert listed.status_code == 200
    assert listed.json()["total"] >= 2


def test_no_se_puede_quitar_al_ultimo_tecnico(clean_db: None) -> None:
    session = _tecnico()
    me = session.request("GET", "/api/v1/auth/me")
    user_id = me.json()["id"]
    demoted = session.write("PATCH", f"/api/v1/users/{user_id}", {"rol": "cliente"})
    assert demoted.status_code == 409
    created = session.write(
        "POST",
        "/api/v1/users",
        {
            "nombre": "Otto",
            "email": "otto@example.com",
            "password": PASSWORD,
            "rol": "tecnico",
        },
    )
    removed = session.write(
        "PATCH",
        f"/api/v1/users/{created.json()['id']}",
        {"activo": False},
    )
    assert removed.status_code == 200
    still_last = session.write("PATCH", f"/api/v1/users/{user_id}", {"activo": False})
    assert still_last.status_code == 409


def test_logout_cierra_la_sesion(clean_db: None) -> None:
    session = _tecnico()
    logged_out = session.write("POST", "/api/v1/auth/logout")
    assert logged_out.status_code == 204
    cleared = " ".join(logged_out.headers.get_list("set-cookie")).lower()
    assert "access_token=" in cleared
    assert "max-age=0" in cleared
    assert session.request("GET", "/api/v1/auth/me").status_code == 401


def test_cli_no_duplica_correo(clean_db: None) -> None:
    args = [
        "create-tecnico",
        "--nombre",
        "Ada",
        "--email",
        "ada@example.com",
        "--password",
        PASSWORD,
    ]
    assert main(args) == 0
    assert main(args) == 1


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
