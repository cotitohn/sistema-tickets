from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import hash_password
from app.models.domain import User
from app.models.enums import Rol
from app.repositories import user as user_repository
from app.schemas.user import UserCreate, UserUpdate

LAST_TECNICO = "Debe quedar al menos un técnico activo"
EMAIL_EN_USO = "Ese correo ya está registrado"


def create_user(
    db: Session,
    data: UserCreate,
    *,
    debe_cambiar_password: bool,
) -> User:
    if user_repository.get_by_email(db, data.email) is not None:
        raise AppError(409, EMAIL_EN_USO)
    user = User(
        nombre=data.nombre,
        email=data.email,
        password_hash=hash_password(data.password),
        rol=data.rol,
        activo=True,
        debe_cambiar_password=debe_cambiar_password,
    )
    try:
        return user_repository.add(db, user)
    except IntegrityError as exc:
        db.rollback()
        raise AppError(409, EMAIL_EN_USO) from exc


def update_user(db: Session, user_id: int, data: UserUpdate) -> User:
    user = user_repository.get_by_id(db, user_id)
    if user is None:
        raise AppError(404, "Usuario no encontrado")
    next_rol = data.rol if data.rol is not None else user.rol
    next_activo = data.activo if data.activo is not None else user.activo
    removes_active_tecnico = (
        user.rol == Rol.tecnico
        and user.activo
        and not (next_rol == Rol.tecnico and next_activo)
    )
    if removes_active_tecnico and user_repository.count_active_tecnicos(db) <= 1:
        raise AppError(409, LAST_TECNICO)
    if data.nombre is not None:
        user.nombre = data.nombre
    user.rol = next_rol
    user.activo = next_activo
    return user_repository.save(db, user)


def list_users(db: Session, limit: int, offset: int) -> tuple[list[User], int]:
    return user_repository.list_users(db, limit, offset)
