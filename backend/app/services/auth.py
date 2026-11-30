from datetime import UTC, datetime

from fastapi import Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import hash_password, verify_password, verify_password_dummy
from app.models.domain import User
from app.repositories import login_attempt as attempts
from app.repositories import user as user_repository
from app.schemas.auth import PasswordChange

INVALID_LOGIN = "Credenciales inválidas"
IP_LIMIT = "Demasiados intentos. Intenta más tarde."


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64] or "unknown"
    if request.client is None:
        return "unknown"
    return request.client.host


def login(db: Session, request: Request, email: str, password: str) -> User:
    settings = get_settings()
    normalized = email.strip().lower()
    now = datetime.now(UTC)
    ip_key = f"ip:{client_ip(request)}"
    email_key = f"email:{normalized}"
    if attempts.is_locked(attempts.get(db, ip_key), now):
        raise AppError(429, IP_LIMIT)
    if attempts.is_locked(attempts.get(db, email_key), now):
        raise AppError(401, INVALID_LOGIN)

    user = user_repository.get_by_email(db, normalized)
    password_ok = False
    if user is None:
        verify_password_dummy(password)
    else:
        password_ok = verify_password(password, user.password_hash)
    if user is None or not password_ok or not user.activo:
        attempts.register_failure(db, email_key, lock_after=settings.login_max_failures)
        attempts.register_failure(db, ip_key, lock_after=settings.login_ip_max_failures)
        raise AppError(401, INVALID_LOGIN)

    attempts.clear(db, email_key)
    return user


def change_password(db: Session, user: User, data: PasswordChange) -> None:
    if not verify_password(data.current_password, user.password_hash):
        raise AppError(400, "La contraseña actual no es correcta")
    if data.current_password == data.new_password:
        raise AppError(400, "La contraseña nueva debe ser distinta")
    user.password_hash = hash_password(data.new_password)
    user.debe_cambiar_password = False
    db.commit()
