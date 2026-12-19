import asyncio
import logging
from collections.abc import Generator
from contextlib import contextmanager
from time import monotonic

import httpx2

from src.infrastructure.config import Settings

logger = logging.getLogger(__name__)


class CircuitOpenError(Exception):
    pass


class TransientError(Exception):
    pass


class CircuitBreaker:
    def __init__(self, threshold: int, cooldown: float) -> None:
        self.threshold = threshold
        self.cooldown = cooldown
        self.failures = 0
        self.retry_at = 0.0
        self.probing = False

    @contextmanager
    def permit(self) -> Generator[None]:
        if self.probing or monotonic() < self.retry_at:
            raise CircuitOpenError

        probe = self.retry_at > 0
        self.probing = probe

        try:
            yield
        except TransientError:
            self.failures += 1
            if self.failures >= self.threshold:
                self.retry_at = monotonic() + self.cooldown
            raise
        else:
            if probe or not self.retry_at:
                self.failures = 0
                self.retry_at = 0
        finally:
            if probe:
                self.probing = False


class ReliableHttp:
    def __init__(
        self,
        client: httpx2.AsyncClient,
        settings: Settings,
        breaker: CircuitBreaker | None = None,
    ) -> None:
        self.client = client
        self.settings = settings
        self.slots = asyncio.Semaphore(settings.check_concurrency)
        self.breaker = breaker or CircuitBreaker(
            settings.check_failure_threshold,
            settings.check_cooldown,
        )

    async def send(self, request: httpx2.Request) -> httpx2.Response:
        if request.method != "GET" and not request.headers.get("Idempotency-Key"):
            raise ValueError("Retries require an idempotency key")

        check_id = request.headers.get("Idempotency-Key", "-")
        try:
            async with self.slots:
                with self.breaker.permit():
                    response = await self._attempts(request)
        except CircuitOpenError:
            logger.warning(
                "stage=delivery check_id=%s reason=circuit_open retry_after_s=%.2f",
                check_id,
                max(0, self.breaker.retry_at - monotonic()),
            )
            raise
        except TransientError:
            logger.warning(
                "stage=delivery check_id=%s reason=retries_exhausted failures=%d circuit_open=%s",
                check_id,
                self.breaker.failures,
                self.breaker.retry_at > 0,
            )
            raise
        if not response.is_success:
            logger.warning(
                "stage=delivery check_id=%s reason=http_%d retry=false",
                check_id,
                response.status_code,
            )
        response.raise_for_status()
        return response

    async def _attempts(self, request: httpx2.Request) -> httpx2.Response:
        failure: Exception | None = None

        for attempt in range(self.settings.check_retries + 1):
            try:
                async with asyncio.timeout(self.settings.check_timeout):
                    response = await self.client.send(request)
            except (TimeoutError, httpx2.TransportError, httpx2.DecodingError) as exc:
                failure = exc
                reason = type(exc).__name__
            else:
                code = response.status_code
                if code not in {408, 429} and not response.is_server_error:
                    return response
                failure = RuntimeError(f"HTTP {response.status_code}")
                reason = f"http_{code}"
            delay = (
                self.settings.check_backoff * 2**attempt
                if attempt < self.settings.check_retries
                else None
            )
            logger.warning(
                "stage=delivery check_id=%s attempt=%d/%d reason=%s retry_in_s=%s",
                request.headers.get("Idempotency-Key", "-"),
                attempt + 1,
                self.settings.check_retries + 1,
                reason,
                delay if delay is not None else "-",
            )
            if delay is not None:
                await asyncio.sleep(delay)

        raise TransientError("Check service unavailable") from failure
