import re
import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.models.domain import TicketAttachment, User
from app.repositories import attachment as attachment_repository
from app.services import ticket as ticket_service

NOT_FOUND = "Ticket no encontrado"
IMAGE_NOT_FOUND = "Imagen no encontrada"
COMMENT_NOT_FOUND = "Comentario no encontrado"
NOT_IMAGE = "Solo se permiten imágenes JPEG, PNG o WebP"
TOO_BIG = "La imagen supera el tamaño permitido"
TOO_MANY_TICKET = "Este ticket ya tiene el máximo de imágenes"
TOO_MANY_COMMENT = "Este comentario ya tiene el máximo de imágenes"
STORE_FAILED = "No se pudo guardar la imagen"
STORED_NAME = re.compile(r"^[0-9a-f]{32}\.(jpg|png|webp)$")


def list_attachments(
    db: Session,
    actor: User,
    ticket_id: int,
    limit: int,
    offset: int,
) -> tuple[list[TicketAttachment], int]:
    ticket_service.get_ticket(db, actor, ticket_id)
    return attachment_repository.list_for_ticket(db, ticket_id, limit, offset)


def open_attachment(
    db: Session,
    actor: User,
    ticket_id: int,
    attachment_id: int,
) -> Path:
    ticket_service.get_ticket(db, actor, ticket_id)
    stored = attachment_repository.get_for_ticket(db, ticket_id, attachment_id)
    if stored is None:
        raise AppError(404, IMAGE_NOT_FOUND)
    path = _path(stored.almacenado)
    if not path.is_file():
        raise AppError(404, IMAGE_NOT_FOUND)
    return path


def save_attachment(
    db: Session,
    actor: User,
    ticket_id: int,
    upload: UploadFile,
    comment_id: int | None,
) -> TicketAttachment:
    ticket_service.get_ticket(db, actor, ticket_id)
    settings = get_settings()
    if comment_id is not None:
        comment = attachment_repository.comment_on_ticket(db, ticket_id, comment_id)
        if comment is None:
            raise AppError(404, COMMENT_NOT_FOUND)
        if (
            attachment_repository.count_for_comment(db, comment_id)
            >= settings.attachment_max_per_comment
        ):
            raise AppError(409, TOO_MANY_COMMENT)
    elif (
        attachment_repository.count_for_ticket(db, ticket_id)
        >= settings.attachment_max_per_ticket
    ):
        raise AppError(409, TOO_MANY_TICKET)

    data = upload.file.read(settings.attachment_max_bytes + 1)
    if len(data) > settings.attachment_max_bytes:
        raise AppError(413, TOO_BIG)
    detected = _detect(data)
    if detected is None:
        raise AppError(422, NOT_IMAGE)
    mime, extension = detected
    stored_name = f"{uuid.uuid4().hex}{extension}"
    path = _path(stored_name)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.write_bytes(data)
    except OSError:
        raise AppError(500, STORE_FAILED) from None

    attachment = TicketAttachment(
        ticket_id=ticket_id,
        comment_id=comment_id,
        autor_id=actor.id,
        nombre_original=_nombre(upload.filename),
        almacenado=stored_name,
        tipo_mime=mime,
        tamano_bytes=len(data),
    )
    try:
        return attachment_repository.add(db, attachment)
    except Exception:
        path.unlink(missing_ok=True)
        raise


def _detect(data: bytes) -> tuple[str, str] | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", ".jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", ".png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp", ".webp"
    return None


def _nombre(original: str | None) -> str:
    raw = (original or "imagen").replace("\\", "/").rsplit("/", 1)[-1]
    cleaned = "".join(char for char in raw if char.isprintable() and char not in "\r\n")
    cleaned = cleaned.strip()[:200]
    return cleaned or "imagen"


def _path(stored_name: str) -> Path:
    if STORED_NAME.fullmatch(stored_name) is None:
        raise AppError(404, NOT_FOUND)
    root = Path(get_settings().attachments_dir).resolve()
    path = (root / stored_name).resolve()
    if path.parent != root:
        raise AppError(404, NOT_FOUND)
    return path
