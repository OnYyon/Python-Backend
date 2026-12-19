"""Optional transport for queued code and similarity checks."""

import asyncio
import logging

import httpx

from src.models import CheckRun
from src.repository.contract import CourseRepository
from src.services.assessment.outbox import dispatch_pending

logger = logging.getLogger(__name__)


async def send_checks(
    repo: CourseRepository,
    client: httpx.AsyncClient,
    url: str,
    timeout: float,
    concurrency: int,
) -> None:
    async def publish(run: CheckRun) -> None:
        async with asyncio.timeout(timeout):
            response = await client.post(
                url,
                json=run.model_dump(mode="json", exclude_none=True),
                headers={"Idempotency-Key": str(run.id)},
            )
            response.raise_for_status()

    await dispatch_pending(repo, publish, concurrency=concurrency)


async def relay_checks(
    repo: CourseRepository,
    url: str,
    timeout: float,
    concurrency: int,
) -> None:
    async with httpx.AsyncClient(timeout=timeout) as client:
        while True:
            try:
                await send_checks(repo, client, url, timeout, concurrency)
            except Exception:
                logger.exception(
                    "Check delivery failed. Unconfirmed messages remain queued.",
                )
            await asyncio.sleep(5)
