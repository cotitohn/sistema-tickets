import argparse
import sys

from pydantic import ValidationError

from app.core.exceptions import AppError
from app.db.session import get_session_factory
from app.models.enums import Rol
from app.schemas.user import UserCreate
from app.services import user as user_service


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create-tecnico")
    create.add_argument("--nombre", required=True)
    create.add_argument("--email", required=True)
    create.add_argument("--password", required=True)
    args = parser.parse_args(argv)
    if args.command == "create-tecnico":
        return _create_tecnico(args.nombre, args.email, args.password)
    return 1


def _create_tecnico(nombre: str, email: str, password: str) -> int:
    try:
        data = UserCreate(
            nombre=nombre,
            email=email,
            password=password,
            rol=Rol.tecnico,
        )
    except ValidationError:
        print("Datos inválidos", file=sys.stderr)
        return 1
    db = get_session_factory()()
    try:
        user = user_service.create_user(db, data, debe_cambiar_password=False)
    except AppError as exc:
        print(exc.detail, file=sys.stderr)
        return 1
    finally:
        db.close()
    print(f"Técnico creado: {user.email}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
