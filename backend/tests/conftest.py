import os
from collections.abc import Iterator

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://tickets:test@db:5432/tickets",
)
os.environ.setdefault("APP_ENV", "test")

import httpx  # noqa: E402
import pytest  # noqa: E402

from app.db.session import get_db  # noqa: E402
from app.main import app  # noqa: E402


class FakeDb:
    def execute(self, _statement: object) -> None:
        return None


class BrokenDb:
    def execute(self, _statement: object) -> None:
        raise RuntimeError("db down")


def _client_for(database: object) -> httpx.Client:
    def override_db() -> Iterator[object]:
        yield database

    app.dependency_overrides[get_db] = override_db
    transport = httpx.ASGITransport(app=app)
    return httpx.Client(transport=transport, base_url="http://test")


@pytest.fixture
def client() -> Iterator[httpx.Client]:
    http = _client_for(FakeDb())
    try:
        yield http
    finally:
        http.close()
        app.dependency_overrides.clear()


@pytest.fixture
def client_db_down() -> Iterator[httpx.Client]:
    http = _client_for(BrokenDb())
    try:
        yield http
    finally:
        http.close()
        app.dependency_overrides.clear()
