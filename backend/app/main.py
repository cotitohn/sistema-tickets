import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.health import router as health_router
from app.api.v1.router import router as v1_router
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import CSRF_COOKIE, CSRF_HEADER, tokens_match

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def create_app() -> FastAPI:
    settings = get_settings()
    show_docs = settings.app_env == "development"
    logging.basicConfig(level=logging.INFO)
    app = FastAPI(
        title="Sistema de Tickets IT",
        debug=False,
        docs_url="/docs" if show_docs else None,
        redoc_url="/redoc" if show_docs else None,
        openapi_url="/openapi.json" if show_docs else None,
    )

    @app.middleware("http")
    async def csrf_protect(request: Request, call_next):
        if request.method in UNSAFE_METHODS and not tokens_match(
            request.cookies.get(CSRF_COOKIE),
            request.headers.get(CSRF_HEADER),
        ):
            return JSONResponse(
                status_code=403,
                content={"detail": "CSRF token inválido"},
            )
        return await call_next(request)

    @app.exception_handler(AppError)
    def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    app.include_router(health_router)
    app.include_router(v1_router, prefix="/api/v1")
    return app


app = create_app()
