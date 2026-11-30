"""Agrega la aprobación opcional de un ticket.

Revision ID: b7c1e0a94f22
Revises: c4e8a1b92d07
Create Date: 2026-11-30 20:30:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b7c1e0a94f22"
down_revision: str | Sequence[str] | None = "c4e8a1b92d07"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(
            "ALTER TYPE estado_ticket ADD VALUE IF NOT EXISTS 'pendiente_aprobacion'"
        )
        op.execute("ALTER TYPE estado_ticket ADD VALUE IF NOT EXISTS 'aprobado'")
    op.add_column("tickets", sa.Column("aprobador_id", sa.Integer(), nullable=True))
    op.add_column(
        "tickets",
        sa.Column("aprobacion_titulo", sa.String(length=200), nullable=True),
    )
    op.add_column(
        "tickets",
        sa.Column("aprobacion_descripcion", sa.Text(), nullable=True),
    )
    op.create_index("ix_tickets_aprobador_id", "tickets", ["aprobador_id"])
    op.create_foreign_key(
        op.f("fk_tickets_aprobador_id_users"),
        "tickets",
        "users",
        ["aprobador_id"],
        ["id"],
        ondelete="RESTRICT",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_tickets_aprobador_id_users"),
        "tickets",
        type_="foreignkey",
    )
    op.drop_index("ix_tickets_aprobador_id", table_name="tickets")
    op.drop_column("tickets", "aprobacion_descripcion")
    op.drop_column("tickets", "aprobacion_titulo")
    op.drop_column("tickets", "aprobador_id")
    op.execute("ALTER TABLE tickets ALTER COLUMN estado DROP DEFAULT")
    op.execute("ALTER TABLE tickets ALTER COLUMN estado TYPE text USING estado::text")
    op.execute("DROP TYPE estado_ticket")
    op.execute(
        "CREATE TYPE estado_ticket AS ENUM "
        "('abierto', 'en_progreso', 'esperando_cliente', 'cerrado')"
    )
    op.execute(
        "ALTER TABLE tickets ALTER COLUMN estado TYPE estado_ticket "
        "USING estado::estado_ticket"
    )
    op.execute("ALTER TABLE tickets ALTER COLUMN estado SET DEFAULT 'abierto'")
