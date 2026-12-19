from fastapi import Request
from starlette.types import ASGIApp, Receive, Scope, Send

from src.infrastructure.http.middleware import problem
from src.infrastructure.redis.limits import FixedWindowLimit
from src.models.errors import ServiceError


class RateLimitMiddleware:
    def __init__(self, app: ASGIApp, limiter: FixedWindowLimit) -> None:
        self.app = app
        self.limiter = limiter

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        client = scope.get("client")
        address = client[0] if client else "unknown"
        retry = await self.limiter.retry_after(address)

        if retry:
            error = ServiceError(
                429,
                "IP_RATE_LIMIT",
                "Too many requests from this IP address",
                retry_after=retry,
            )
            await problem(Request(scope), error)(scope, receive, send)
            return

        await self.app(scope, receive, send)
