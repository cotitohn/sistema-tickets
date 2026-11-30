"""Crea las tablas del dominio.

Revision ID: 611de12d152e
Revises:
Create Date: 2026-11-30 16:34:06.064463

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "611de12d152e"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "rol",
            sa.Enum("tecnico", "cliente", name="rol_usuario"),
            nullable=False,
        ),
        sa.Column(
            "activo",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "debe_cambiar_password",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "email = lower(email)",
            name=op.f("ck_users_email_lowercase"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )
    op.create_table(
        "tickets",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("titulo", sa.String(length=200), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column(
            "estado",
            sa.Enum(
                "abierto",
                "en_progreso",
                "esperando_cliente",
                "cerrado",
                name="estado_ticket",
            ),
            server_default=sa.text("'abierto'"),
            nullable=False,
        ),
        sa.Column(
            "prioridad",
            sa.Enum("baja", "media", "alta", "urgente", name="prioridad_ticket"),
            nullable=False,
        ),
        sa.Column("categoria", sa.String(length=80), nullable=False),
        sa.Column("creado_por", sa.Integer(), nullable=False),
        sa.Column("asignado_a", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["asignado_a"],
            ["users.id"],
            name=op.f("fk_tickets_asignado_a_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["creado_por"],
            ["users.id"],
            name=op.f("fk_tickets_creado_por_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tickets")),
    )
    op.create_index(
        op.f("ix_tickets_asignado_a"),
        "tickets",
        ["asignado_a"],
        unique=False,
    )
    op.create_index(
        op.f("ix_tickets_creado_por"),
        "tickets",
        ["creado_por"],
        unique=False,
    )
    op.create_index(op.f("ix_tickets_estado"), "tickets", ["estado"], unique=False)
    op.create_table(
        "ticket_comments",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("ticket_id", sa.Integer(), nullable=False),
        sa.Column("autor_id", sa.Integer(), nullable=False),
        sa.Column("mensaje", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["autor_id"],
            ["users.id"],
            name=op.f("fk_ticket_comments_autor_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["ticket_id"],
            ["tickets.id"],
            name=op.f("fk_ticket_comments_ticket_id_tickets"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ticket_comments")),
    )
    op.create_index(
        op.f("ix_ticket_comments_ticket_id"),
        "ticket_comments",
        ["ticket_id"],
        unique=False,
    )
    op.create_table(
        "ticket_events",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("ticket_id", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=False),
        sa.Column("tipo", sa.String(length=50), nullable=False),
        sa.Column("detalle", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["users.id"],
            name=op.f("fk_ticket_events_actor_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["ticket_id"],
            ["tickets.id"],
            name=op.f("fk_ticket_events_ticket_id_tickets"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ticket_events")),
    )
    op.create_index(
        op.f("ix_ticket_events_ticket_id"),
        "ticket_events",
        ["ticket_id"],
        unique=False,
    )
    op.execute("""
        CREATE FUNCTION tickets_set_updated_at() RETURNS trigger AS $$
        BEGIN
            NEW.updated_at = now();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """)
    op.execute("""
        CREATE TRIGGER trg_tickets_set_updated_at
        BEFORE UPDATE ON tickets
        FOR EACH ROW
        EXECUTE FUNCTION tickets_set_updated_at()
        """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_tickets_set_updated_at ON tickets")
    op.execute("DROP FUNCTION IF EXISTS tickets_set_updated_at()")
    op.drop_index(op.f("ix_ticket_events_ticket_id"), table_name="ticket_events")
    op.drop_table("ticket_events")
    op.drop_index(op.f("ix_ticket_comments_ticket_id"), table_name="ticket_comments")
    op.drop_table("ticket_comments")
    op.drop_index(op.f("ix_tickets_estado"), table_name="tickets")
    op.drop_index(op.f("ix_tickets_creado_por"), table_name="tickets")
    op.drop_index(op.f("ix_tickets_asignado_a"), table_name="tickets")
    op.drop_table("tickets")
    op.drop_table("users")
    op.execute("DROP TYPE IF EXISTS prioridad_ticket")
    op.execute("DROP TYPE IF EXISTS estado_ticket")
    op.execute("DROP TYPE IF EXISTS rol_usuario")
