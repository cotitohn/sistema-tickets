from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import ACCESS_COOKIE, read_access_token
from app.db.session import get_db
from app.models.domain import User
from app.models.enums import Rol
from app.repositories import user as user_repository


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(ACCESS_COOKIE)
    user_id = read_access_token(token) if token else None
    if user_id is None:
        raise AppError(401, "No autenticado")
    user = user_repository.get_by_id(db, user_id)
    if user is None or not user.activo:
        raise AppError(401, "No autenticado")
    return user


def require_password_changed(user: User = Depends(get_current_user)) -> User:
    if user.debe_cambiar_password:
        raise AppError(403, "Debes cambiar tu contraseña")
    return user


def require_tecnico(user: User = Depends(require_password_changed)) -> User:
    if user.rol != Rol.tecnico:
        raise AppError(403, "No autorizado")
    return user
