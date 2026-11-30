from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.domain import User
from app.models.enums import Rol


def get_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def add(db: Session, user: User) -> User:
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def save(db: Session, user: User) -> User:
    db.commit()
    db.refresh(user)
    return user


def list_users(db: Session, limit: int, offset: int) -> tuple[list[User], int]:
    total = db.scalar(select(func.count()).select_from(User)) or 0
    rows = db.scalars(select(User).order_by(User.id).limit(limit).offset(offset)).all()
    return list(rows), total


def count_active_tecnicos(db: Session) -> int:
    total = db.scalar(
        select(func.count())
        .select_from(User)
        .where(User.rol == Rol.tecnico, User.activo.is_(True))
    )
    return int(total or 0)
