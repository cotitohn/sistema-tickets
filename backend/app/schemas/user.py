import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import Rol

_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def _correo(value: str) -> str:
    email = value.strip().lower()
    if not _EMAIL.fullmatch(email):
        raise ValueError("El correo no es válido")
    return email


def _nombre(value: str) -> str:
    nombre = value.strip()
    if not nombre:
        raise ValueError("El nombre es obligatorio")
    return nombre


class UserCreate(BaseModel):
    nombre: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=12, max_length=128)
    rol: Rol

    @field_validator("nombre")
    @classmethod
    def limpiar_nombre(cls, value: str) -> str:
        return _nombre(value)

    @field_validator("email")
    @classmethod
    def normalizar_email(cls, value: str) -> str:
        return _correo(value)


class UserUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=1, max_length=120)
    rol: Rol | None = None
    activo: bool | None = None

    @field_validator("nombre")
    @classmethod
    def limpiar_nombre(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _nombre(value)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    email: str
    rol: Rol
    activo: bool
    debe_cambiar_password: bool
    created_at: datetime


class UserPage(BaseModel):
    items: list[UserRead]
    total: int
    limit: int
    offset: int
