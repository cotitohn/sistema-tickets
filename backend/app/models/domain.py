from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import (
    EstadoTicket,
    PrioridadTicket,
    Rol,
    estado_ticket_enum,
    prioridad_ticket_enum,
    rol_enum,
)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("email = lower(email)", name="email_lowercase"),)

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    rol: Mapped[Rol] = mapped_column(rol_enum)
    activo: Mapped[bool] = mapped_column(default=True, server_default=text("true"))
    debe_cambiar_password: Mapped[bool] = mapped_column(
        default=True,
        server_default=text("true"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    tickets_creados: Mapped[list["Ticket"]] = relationship(
        back_populates="creador",
        foreign_keys="Ticket.creado_por",
    )
    tickets_asignados: Mapped[list["Ticket"]] = relationship(
        back_populates="asignado",
        foreign_keys="Ticket.asignado_a",
    )
    comentarios: Mapped[list["TicketComment"]] = relationship(back_populates="autor")
    eventos: Mapped[list["TicketEvent"]] = relationship(back_populates="actor")
    adjuntos: Mapped[list["TicketAttachment"]] = relationship(back_populates="autor")


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    titulo: Mapped[str] = mapped_column(String(200))
    descripcion: Mapped[str] = mapped_column(Text())
    estado: Mapped[EstadoTicket] = mapped_column(
        estado_ticket_enum,
        default=EstadoTicket.abierto,
        server_default=text("'abierto'"),
        index=True,
    )
    prioridad: Mapped[PrioridadTicket] = mapped_column(prioridad_ticket_enum)
    categoria: Mapped[str] = mapped_column(String(80))
    creado_por: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
    )
    asignado_a: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
    )
    aprobador_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        index=True,
    )
    aprobacion_titulo: Mapped[str | None] = mapped_column(String(200))
    aprobacion_descripcion: Mapped[str | None] = mapped_column(Text())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    creador: Mapped[User] = relationship(
        back_populates="tickets_creados",
        foreign_keys=[creado_por],
    )
    asignado: Mapped[User | None] = relationship(
        back_populates="tickets_asignados",
        foreign_keys=[asignado_a],
    )
    aprobador: Mapped[User | None] = relationship(foreign_keys=[aprobador_id])
    comentarios: Mapped[list["TicketComment"]] = relationship(back_populates="ticket")
    eventos: Mapped[list["TicketEvent"]] = relationship(back_populates="ticket")
    adjuntos: Mapped[list["TicketAttachment"]] = relationship(back_populates="ticket")


class TicketComment(Base):
    __tablename__ = "ticket_comments"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    ticket_id: Mapped[int] = mapped_column(
        ForeignKey("tickets.id", ondelete="RESTRICT"),
        index=True,
    )
    autor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    mensaje: Mapped[str] = mapped_column(Text())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    ticket: Mapped[Ticket] = relationship(back_populates="comentarios")
    autor: Mapped[User] = relationship(back_populates="comentarios")
    adjuntos: Mapped[list["TicketAttachment"]] = relationship(
        back_populates="comentario"
    )


class TicketEvent(Base):
    __tablename__ = "ticket_events"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    ticket_id: Mapped[int] = mapped_column(
        ForeignKey("tickets.id", ondelete="RESTRICT"),
        index=True,
    )
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    tipo: Mapped[str] = mapped_column(String(50))
    detalle: Mapped[str | None] = mapped_column(Text())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    ticket: Mapped[Ticket] = relationship(back_populates="eventos")
    actor: Mapped[User] = relationship(back_populates="eventos")


class TicketAttachment(Base):
    __tablename__ = "ticket_attachments"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    ticket_id: Mapped[int] = mapped_column(
        ForeignKey("tickets.id", ondelete="RESTRICT"),
        index=True,
    )
    comment_id: Mapped[int | None] = mapped_column(
        ForeignKey("ticket_comments.id", ondelete="RESTRICT"),
        index=True,
    )
    autor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    nombre_original: Mapped[str] = mapped_column(String(200))
    almacenado: Mapped[str] = mapped_column(String(64), unique=True)
    tipo_mime: Mapped[str] = mapped_column(String(40))
    tamano_bytes: Mapped[int] = mapped_column(Integer())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    ticket: Mapped[Ticket] = relationship(back_populates="adjuntos")
    comentario: Mapped[TicketComment | None] = relationship(back_populates="adjuntos")
    autor: Mapped[User] = relationship(back_populates="adjuntos")
