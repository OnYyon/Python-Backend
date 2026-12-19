import asyncio
import logging

import httpx

from src.infrastructure.config import Settings
from src.infrastructure.http.resilience import CircuitOpenError, ReliableHttp
from src.models import CheckRun
from src.repository.contract import CourseRepository
from src.services.assessment.outbox import dispatch_pending

logger = logging.getLogger(__name__)


class CheckPublisher:
    def __init__(self, client: httpx.AsyncClient, settings: Settings) -> None:
        if settings.check_queue_url is None:
            raise ValueError("CHECK_QUEUE_URL is required")

        self.url = str(settings.check_queue_url)
        self.http = ReliableHttp(client, settings)

    async def publish(self, run: CheckRun) -> None:
        request = httpx.Request(
            "POST",
            self.url,
            json=run.model_dump(mode="json", exclude_none=True),
            headers={"Idempotency-Key": str(run.id)},
        )
        await self.http.send(request)


async def relay_checks(repo: CourseRepository, settings: Settings) -> None:
    async with httpx.AsyncClient(timeout=settings.check_timeout) as client:
        publisher = CheckPublisher(client, settings)

        while True:
            try:
                await dispatch_pending(
                    repo,
                    publisher.publish,
                    concurrency=settings.check_concurrency,
                )
            except CircuitOpenError:
                logger.warning("Check service circuit open")
            except Exception:
                logger.exception("Check delivery failed. Messages remain queued.")

            await asyncio.sleep(settings.check_poll_interval)
