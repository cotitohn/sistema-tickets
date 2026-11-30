import os
from collections.abc import Iterator

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://tickets:test@db:5432/tickets",
)
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-with-32-characters-min")
os.environ.setdefault("COOKIE_SECURE", "false")

import anyio  # noqa: E402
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


class ApiClient:
    """Cliente síncrono sobre el transporte ASGI async de httpx."""

    def __init__(self, database: object) -> None:
        self._database = database

    def get(self, path: str) -> httpx.Response:
        def override_db() -> Iterator[object]:
            yield self._database

        app.dependency_overrides[get_db] = override_db

        async def request() -> httpx.Response:
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(
                transport=transport,
                base_url="http://test",
            ) as client:
                response = await client.get(path)
                await response.aread()
                return response

        return anyio.run(request)

    def close(self) -> None:
        return None


def _client_for(database: object) -> ApiClient:
    return ApiClient(database)


@pytest.fixture
def client() -> Iterator[ApiClient]:
    http = _client_for(FakeDb())
    try:
        yield http
    finally:
        http.close()
        app.dependency_overrides.clear()


@pytest.fixture
def client_db_down() -> Iterator[ApiClient]:
    http = _client_for(BrokenDb())
    try:
        yield http
    finally:
        http.close()
        app.dependency_overrides.clear()
