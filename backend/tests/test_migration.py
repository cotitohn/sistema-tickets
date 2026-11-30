import os
from collections.abc import Iterator
from contextlib import redirect_stdout
from io import StringIO

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.engine.url import make_url
from sqlalchemy.exc import IntegrityError

TEST_DATABASE = "tickets_test"


def _config() -> Config:
    return Config("alembic.ini")


def _public_tables(conn: Connection) -> set[str]:
    rows = conn.execute(
        text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
    ).scalars()
    return set(rows)


def test_una_sola_cabeza() -> None:
    heads = ScriptDirectory.from_config(_config()).get_heads()
    assert heads == ["e3a9c4d17b58"]


def test_sql_offline_crea_y_borra_el_dominio() -> None:
    cfg = _config()
    upgrade = StringIO()
    with redirect_stdout(upgrade):
        command.upgrade(cfg, "head", sql=True)
    sql = upgrade.getvalue().lower()
    for fragment in (
        "create table users",
        "create table tickets",
        "create table ticket_comments",
        "create table ticket_events",
        "ck_users_email_lowercase",
        "ix_tickets_creado_por",
        "ix_tickets_estado",
        "ix_tickets_asignado_a",
        "ix_ticket_comments_ticket_id",
        "ix_ticket_events_ticket_id",
        "tickets_set_updated_at",
        "rol_usuario",
        "estado_ticket",
        "prioridad_ticket",
        "create table login_attempts",
        "create table ticket_attachments",
    ):
        assert fragment in sql

    downgrade = StringIO()
    with redirect_stdout(downgrade):
        command.downgrade(cfg, "c4e8a1b92d07:base", sql=True)
    down = downgrade.getvalue().lower()
    for fragment in (
        "drop table users",
        "drop table tickets",
        "drop type if exists rol_usuario",
        "drop type if exists estado_ticket",
        "drop type if exists prioridad_ticket",
        "drop function if exists tickets_set_updated_at",
        "drop table login_attempts",
    ):
        assert fragment in down

    attachments = StringIO()
    with redirect_stdout(attachments):
        command.downgrade(cfg, "e3a9c4d17b58:b7c1e0a94f22", sql=True)
    assert "drop table ticket_attachments" in attachments.getvalue().lower()


@pytest.fixture
def migrated_engine() -> Iterator[Engine]:
    raw_url = os.environ.get("DATABASE_URL", "")
    database = make_url(raw_url).database if raw_url else None
    if database != TEST_DATABASE:
        pytest.skip("DATABASE_URL debe apuntar a la base aislada tickets_test")

    engine = create_engine(raw_url, pool_pre_ping=True)
    cfg = _config()
    upgraded = False
    try:
        with engine.connect() as conn:
            assert _public_tables(conn) <= {"alembic_version"}
        command.upgrade(cfg, "head")
        upgraded = True
        yield engine
    finally:
        if upgraded:
            command.downgrade(cfg, "base")
        engine.dispose()


def test_upgrade_coincide_con_los_modelos_y_downgrade_limpia(
    migrated_engine: Engine,
) -> None:
    cfg = _config()
    command.check(cfg)
    with migrated_engine.connect() as conn:
        assert {
            "users",
            "tickets",
            "ticket_comments",
            "ticket_events",
            "login_attempts",
            "ticket_attachments",
            "alembic_version",
        } <= _public_tables(conn)
        is_identity = conn.execute(text("""
                SELECT is_identity
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'users'
                  AND column_name = 'id'
                """)).scalar_one()
        assert is_identity == "YES"
        labels = conn.execute(text("""
                SELECT t.typname, e.enumlabel
                FROM pg_type AS t
                JOIN pg_enum AS e ON e.enumtypid = t.oid
                JOIN pg_namespace AS n ON n.oid = t.typnamespace
                WHERE n.nspname = 'public'
                ORDER BY t.typname, e.enumsortorder
                """)).all()
        assert labels == [
            ("estado_ticket", "abierto"),
            ("estado_ticket", "en_progreso"),
            ("estado_ticket", "esperando_cliente"),
            ("estado_ticket", "cerrado"),
            ("estado_ticket", "pendiente_aprobacion"),
            ("estado_ticket", "aprobado"),
            ("prioridad_ticket", "baja"),
            ("prioridad_ticket", "media"),
            ("prioridad_ticket", "alta"),
            ("prioridad_ticket", "urgente"),
            ("rol_usuario", "tecnico"),
            ("rol_usuario", "cliente"),
        ]
        indexes = set(conn.execute(text("""
                    SELECT indexname
                    FROM pg_indexes
                    WHERE schemaname = 'public' AND tablename = 'tickets'
                    """)).scalars())
        assert {
            "ix_tickets_creado_por",
            "ix_tickets_estado",
            "ix_tickets_asignado_a",
        } <= indexes

    with pytest.raises(IntegrityError):
        with migrated_engine.begin() as conn:
            conn.execute(text("""
                    INSERT INTO users (nombre, email, password_hash, rol)
                    VALUES ('Ana', 'Ana@example.com', 'hash', 'tecnico')
                    """))

    with migrated_engine.begin() as conn:
        user_id = conn.execute(text("""
                INSERT INTO users (nombre, email, password_hash, rol)
                VALUES ('Ana', 'ana@example.com', 'hash', 'tecnico')
                RETURNING id
                """)).scalar_one()
        conn.execute(
            text("""
                INSERT INTO tickets (
                    titulo, descripcion, prioridad, categoria, creado_por
                )
                VALUES ('Pantalla', 'No enciende', 'media', 'hardware', :user_id)
                """),
            {"user_id": user_id},
        )
        conn.execute(text("""
                UPDATE tickets
                SET titulo = 'Pantalla rota', updated_at = '2000-01-01T00:00:00Z'
                """))
        updated_at, estado = conn.execute(
            text("SELECT updated_at, estado FROM tickets")
        ).one()
        assert estado == "abierto"
        assert updated_at.year > 2000

    command.downgrade(cfg, "base")
    with migrated_engine.connect() as conn:
        assert _public_tables(conn) == {"alembic_version"}
        versions = conn.execute(text("SELECT version_num FROM alembic_version")).all()
        assert versions == []
        leftover = conn.execute(text("""
                SELECT t.typname
                FROM pg_type AS t
                JOIN pg_namespace AS n ON n.oid = t.typnamespace
                WHERE n.nspname = 'public'
                  AND t.typname IN (
                    'rol_usuario', 'estado_ticket', 'prioridad_ticket'
                  )
                """)).all()
        assert leftover == []
        function = conn.execute(text("""
                SELECT proname
                FROM pg_proc
                WHERE proname = 'tickets_set_updated_at'
                """)).all()
        assert function == []

    command.upgrade(cfg, "head")
    command.check(cfg)
