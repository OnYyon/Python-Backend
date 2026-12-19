"""ASGI request correlation and common HTTP error responses."""

import logging
from contextvars import ContextVar
from time import perf_counter
from traceback import format_tb
from uuid import UUID, uuid4

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.models.errors import ServiceError

request_id: ContextVar[str] = ContextVar("request_id", default="")
logger = logging.getLogger("uvicorn.error")


def failure_stage(error: ServiceError) -> str:
    if error.code == "INVALID_WEBHOOK":
        return "webhook"
    if error.code == "HTTP_ERROR":
        return "routing"
    if error.status == 401:
        return "authentication"
    if error.status == 403 or (error.status == 404 and error.log_reason):
        return "authorization"
    if error.status == 429:
        return "rate_limit"
    if error.code == "KEY_REUSED":
        return "idempotency"
    if error.code in {"ATTEMPTS_EXHAUSTED", "CLOSED"}:
        return "submission"
    if error.code in {"DATA_CONFLICT", "CONCURRENT_UPDATE"}:
        return "database"
    if error.status == 400:
        return "validation"
    if error.status >= 500:
        return "internal"
    return "business"


def log_request(scope: Scope, status: int, elapsed: float) -> None:
    route = getattr(scope.get("route"), "path", "unmatched")
    if route == "/service/" and status == 200:
        return
    state = scope.get("state", {})
    actor = state.get("actor")
    error = state.get("failure")
    level = logging.ERROR if status >= 500 else logging.WARNING if status >= 400 else logging.INFO
    logger.log(
        level,
        "request_id=%s method=%s route=%s status=%d duration_ms=%.1f user_id=%s role=%s "
        "check_id=%s stage=%s outcome=%s code=%s reason=%s retry_after_s=%s",
        request_id.get(),
        scope["method"],
        route,
        status,
        elapsed * 1000,
        getattr(actor, "id", "-"),
        getattr(actor, "role", "-"),
        state.get("check_id", "-"),
        failure_stage(error) if error else state.get("stage", "http"),
        state.get("outcome", "rejected" if error else "ok"),
        error.code if error else "-",
        (error.log_reason or error.code) if error else state.get("reason", "-"),
        error.retry_after if error and error.retry_after is not None else "-",
    )


def problem(request: Request, error: ServiceError) -> JSONResponse:
    request.state.failure = error
    headers = {}
    if error.status == 401:
        headers["WWW-Authenticate"] = "Bearer"
    if error.retry_after is not None:
        headers["Retry-After"] = str(error.retry_after)

    return JSONResponse(
        status_code=error.status,
        media_type="application/problem+json",
        content=error.to_dict(
            instance=str(request.url.path),
            request_id=request_id.get(),
        ),
        headers=headers,
    )


class CorrelationMiddleware:
    def __init__(self, app: ASGIApp, /) -> None:
        self.app = app

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        incoming = Headers(scope=scope).get("X-Request-ID", "")
        try:
            correlation = str(UUID(incoming))
        except ValueError:
            correlation = str(uuid4())

        token = request_id.set(correlation)
        start = perf_counter()
        status = None

        async def send_with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)["X-Request-ID"] = correlation

            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception as exc:
            logger.error(
                "request_id=%s stage=internal error=%s frames=%s",
                correlation,
                type(exc).__name__,
                "".join(format_tb(exc.__traceback__)),
            )
            if status is not None:
                raise

            response = problem(
                Request(scope),
                ServiceError(
                    500,
                    "INTERNAL_ERROR",
                    "Internal server error",
                ),
            )
            await response(scope, receive, send_with_id)
        finally:
            if status is not None:
                log_request(scope, status, perf_counter() - start)
            request_id.reset(token)
