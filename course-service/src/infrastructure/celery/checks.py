import asyncio
import logging
from functools import lru_cache
from uuid import UUID

import httpx2
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncEngine

from src.infrastructure.celery.app import app
from src.infrastructure.checks import CheckPublisher
from src.infrastructure.config import Settings, get_settings
from src.infrastructure.http.resilience import CircuitBreaker
from src.repository.database.outbox import reserve_checks
from src.repository.database.repository import SqlAlchemyRepository
from src.repository.database.session import create_engine
from src.services.assessment.outbox import deliver_one

logger = logging.getLogger(__name__)
CHECK_LOCK = text("SELECT pg_try_advisory_lock(hashtextextended(:check_id, 505007))")


@lru_cache
def worker_breaker(threshold: int, cooldown: float) -> CircuitBreaker:
    return CircuitBreaker(threshold, cooldown)


def outbox_engine(settings: Settings) -> AsyncEngine:
    if settings.database_url is None:
        raise RuntimeError("Check delivery requires DATABASE_URL")

    return create_engine(settings.database_url.get_secret_value())


async def claim_pending(settings: Settings) -> list[UUID]:
    engine = outbox_engine(settings)
    try:
        return await reserve_checks(
            engine,
            settings.outbox_batch_size,
            settings.outbox_lease_seconds,
        )
    finally:
        await engine.dispose()


@app.task(
    name="course.dispatch_checks",
    acks_late=True,
    autoretry_for=(OperationalError, OSError),
    retry_backoff=2,
    max_retries=3,
)
def dispatch_checks() -> int:
    settings = get_settings()
    if settings.check_queue_url is None:
        logger.warning("stage=dispatch reason=check_queue_url_missing")
        return 0

    ids = asyncio.run(claim_pending(settings))
    for check_id in ids:
        task = app.tasks["course.send_check"].delay(str(check_id))
        logger.info("stage=dispatch check_id=%s task_id=%s outcome=scheduled", check_id, task.id)

    return len(ids)


async def deliver_check(settings: Settings, check_id: UUID) -> None:
    if settings.check_queue_url is None:
        logger.warning("stage=delivery check_id=%s reason=check_queue_url_missing", check_id)
        return

    engine = outbox_engine(settings)
    try:
        async with engine.connect() as connection:
            acquired = await connection.scalar(CHECK_LOCK, {"check_id": str(check_id)})
            await connection.commit()
            if not acquired:
                logger.info(
                    "stage=delivery check_id=%s outcome=skipped reason=already_locked", check_id
                )
                return

            breaker = worker_breaker(
                settings.check_failure_threshold,
                settings.check_cooldown,
            )
            async with httpx2.AsyncClient(timeout=settings.check_timeout) as client:
                publisher = CheckPublisher(client, settings, breaker)
                repo = SqlAlchemyRepository(engine)
                await deliver_one(repo, check_id, publisher.publish)
    finally:
        await engine.dispose()


@app.task(
    name="course.send_check",
    acks_late=True,
    autoretry_for=(OperationalError, OSError),
    retry_backoff=2,
    max_retries=3,
)
def send_check(check_id: str) -> None:
    asyncio.run(deliver_check(get_settings(), UUID(check_id)))
