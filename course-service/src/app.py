"""Application scaffold. Business and integration implementations are not connected."""

from collections.abc import Sequence

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from src.infrastructure.config import Settings, get_settings
from src.infrastructure.middleware import CorrelationMiddleware, problem
from src.models.errors import ServiceError
from src.routers import router


def create_app(
    settings: Settings | None = None,
    routers: Sequence[APIRouter] | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(**settings.app.model_dump(), version="1.2.0")
    app.add_middleware(CorrelationMiddleware)  # ty: ignore[invalid-argument-type]

    @app.exception_handler(ServiceError)
    async def service_error(request: Request, exc: ServiceError) -> JSONResponse:
        return problem(request, exc)

    @app.exception_handler(NotImplementedError)
    async def not_implemented(request: Request, _exc: NotImplementedError) -> JSONResponse:
        return problem(
            request, ServiceError(501, "NOT_IMPLEMENTED", "Course Service is a scaffold")
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        details = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        return problem(request, ServiceError(400, "BAD_REQUEST", details))

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        return problem(request, ServiceError(exc.status_code, "HTTP_ERROR", str(exc.detail)))

    for api_router in routers if routers is not None else (router,):
        app.include_router(api_router)
    return app
