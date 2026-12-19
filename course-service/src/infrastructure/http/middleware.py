"""ASGI request correlation and common HTTP error responses."""

import logging
from contextvars import ContextVar
from uuid import UUID, uuid4

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.models.errors import ServiceError

request_id: ContextVar[str] = ContextVar("request_id", default="")
logger = logging.getLogger(__name__)


def problem(request: Request, error: ServiceError) -> JSONResponse:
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
        started = False

        async def send_with_id(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                MutableHeaders(scope=message)["X-Request-ID"] = correlation

            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception:
            logger.exception("Unhandled request error; request_id=%s", correlation)
            if started:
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
            request_id.reset(token)
