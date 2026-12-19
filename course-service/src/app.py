import asyncio
from collections.abc import AsyncGenerator, Sequence
from contextlib import AsyncExitStack, asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from src.infrastructure.auth.demo import DemoTokens
from src.infrastructure.auth.jwt import JwtValidator
from src.infrastructure.checks import relay_checks
from src.infrastructure.config import Settings, get_settings
from src.infrastructure.http.middleware import CorrelationMiddleware, problem
from src.infrastructure.http.openapi import document_errors
from src.infrastructure.ports import TokenValidator
from src.models.errors import ServiceError
from src.repository.contract import CourseRepository
from src.repository.database.repository import SqlAlchemyRepository
from src.repository.database.session import create_engine
from src.repository.memory import MemoryRepository
from src.routers import router


def create_app(
    settings: Settings | None = None,
    routers: Sequence[APIRouter] | None = None,
    *,
    repository: CourseRepository | None = None,
    validator: TokenValidator | None = None,
) -> FastAPI:
    settings = settings or get_settings()

    engine = None
    if repository is None:
        if settings.database_url:
            engine = create_engine(settings.database_url.get_secret_value())
            repository = SqlAlchemyRepository(engine)
        else:
            repository = MemoryRepository()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncGenerator[None]:
        async with AsyncExitStack() as stack:
            if engine is not None:
                stack.push_async_callback(engine.dispose)

            if settings.check_queue_url is None:
                yield
                return

            async with asyncio.TaskGroup() as group:
                sender = group.create_task(
                    relay_checks(
                        application.state.repo,
                        str(settings.check_queue_url),
                        settings.check_timeout,
                        settings.check_concurrency,
                    )
                )

                try:
                    yield
                finally:
                    sender.cancel()

    app = FastAPI(**settings.app.model_dump(), version="1.2.0", lifespan=lifespan)
    app.state.repo = repository

    if validator is None:
        if settings.jwt_secret is not None:
            validator = JwtValidator(
                settings.jwt_secret, settings.jwt_issuer, settings.jwt_audience
            )
        elif settings.demo_auth:
            validator = DemoTokens(app.state.repo)

    app.state.validator = validator
    app.add_middleware(CorrelationMiddleware)  # ty: ignore[invalid-argument-type]

    @app.exception_handler(ServiceError)
    async def service_error(request: Request, exc: ServiceError) -> JSONResponse:
        return problem(request, exc)

    @app.exception_handler(RequestValidationError)
    async def validation_error(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        messages = []
        for error in exc.errors():
            location = ".".join(map(str, error["loc"]))
            messages.append(f"{location}: {error['msg']}")
        details = "; ".join(messages)

        return problem(request, ServiceError(400, "BAD_REQUEST", details))

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        return problem(
            request,
            ServiceError(
                exc.status_code,
                "HTTP_ERROR",
                str(exc.detail),
            ),
        )

    for api_router in routers if routers is not None else (router,):
        app.include_router(api_router)

    if routers is None:
        document_errors(app)

    return app
