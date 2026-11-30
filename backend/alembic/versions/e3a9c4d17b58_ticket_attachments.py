"""Agrega las imágenes de un ticket o de un comentario.

Revision ID: e3a9c4d17b58
Revises: b7c1e0a94f22
Create Date: 2026-11-30 21:10:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e3a9c4d17b58"
down_revision: str | Sequence[str] | None = "b7c1e0a94f22"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ticket_attachments",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("ticket_id", sa.Integer(), nullable=False),
        sa.Column("comment_id", sa.Integer(), nullable=True),
        sa.Column("autor_id", sa.Integer(), nullable=False),
        sa.Column("nombre_original", sa.String(length=200), nullable=False),
        sa.Column("almacenado", sa.String(length=64), nullable=False),
        sa.Column("tipo_mime", sa.String(length=40), nullable=False),
        sa.Column("tamano_bytes", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["autor_id"],
            ["users.id"],
            name=op.f("fk_ticket_attachments_autor_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["comment_id"],
            ["ticket_comments.id"],
            name=op.f("fk_ticket_attachments_comment_id_ticket_comments"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["ticket_id"],
            ["tickets.id"],
            name=op.f("fk_ticket_attachments_ticket_id_tickets"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ticket_attachments")),
        sa.UniqueConstraint(
            "almacenado",
            name=op.f("uq_ticket_attachments_almacenado"),
        ),
    )
    op.create_index(
        op.f("ix_ticket_attachments_comment_id"),
        "ticket_attachments",
        ["comment_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_ticket_attachments_ticket_id"),
        "ticket_attachments",
        ["ticket_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_ticket_attachments_ticket_id"),
        table_name="ticket_attachments",
    )
    op.drop_index(
        op.f("ix_ticket_attachments_comment_id"),
        table_name="ticket_attachments",
    )
    op.drop_table("ticket_attachments")
