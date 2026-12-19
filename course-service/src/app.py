from collections.abc import AsyncGenerator, Sequence
from contextlib import AsyncExitStack, asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from starlette.exceptions import HTTPException

from src.infrastructure.auth.demo import DemoTokens
from src.infrastructure.auth.jwt import JwtValidator
from src.infrastructure.config import Settings, get_settings
from src.infrastructure.http.middleware import CorrelationMiddleware, problem
from src.infrastructure.http.openapi import document_errors
from src.infrastructure.http.rate_limit import RateLimitMiddleware
from src.infrastructure.ports import TokenValidator
from src.infrastructure.redis.assignments import AssignmentCache
from src.infrastructure.redis.limits import FixedWindowLimit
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

    redis = None
    if settings.redis_url:
        redis = Redis.from_url(
            settings.redis_url.get_secret_value(),
            decode_responses=True,
            retry=Retry(NoBackoff(), 0),
            socket_connect_timeout=0.3,
            socket_timeout=0.3,
        )

    @asynccontextmanager
    async def lifespan(_application: FastAPI) -> AsyncGenerator[None]:
        async with AsyncExitStack() as stack:
            if redis is not None:
                stack.push_async_callback(redis.aclose)
            if engine is not None:
                stack.push_async_callback(engine.dispose)

            yield

    app = FastAPI(**settings.app.model_dump(), version="1.4.0", lifespan=lifespan)
    app.state.repo = repository
    app.state.settings = settings
    app.state.assignment_cache = (
        AssignmentCache(redis, settings.assignment_cache_ttl) if redis else None
    )
    app.state.check_limit = FixedWindowLimit(
        redis,
        settings.check_rate_limit,
        settings.check_rate_window,
        namespace="check-limit",
    )

    if validator is None:
        if settings.jwt_secret is not None:
            validator = JwtValidator(
                settings.jwt_secret, settings.jwt_issuer, settings.jwt_audience
            )
        elif settings.demo_auth:
            validator = DemoTokens(app.state.repo)

    app.state.validator = validator
    ip_limit = FixedWindowLimit(
        redis,
        settings.ip_rate_limit,
        settings.ip_rate_window,
        namespace="ip-limit",
    )
    app.add_middleware(RateLimitMiddleware, ip_limit)  # ty: ignore[invalid-argument-type]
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
        reasons = []
        for error in exc.errors():
            # Unknown field names may contain arbitrary user input.
            loc = error["loc"]
            field = loc[1] if len(loc) > 1 and error["type"] != "extra_forbidden" else "-"
            reasons.append(f"{loc[0] if loc else '-'}.{field}:{error['type']}")
            location = ".".join(map(str, error["loc"]))
            messages.append(f"{location}: {error['msg']}")
        details = "; ".join(messages)

        return problem(
            request, ServiceError(400, "BAD_REQUEST", details, log_reason=",".join(reasons[:5]))
        )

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
