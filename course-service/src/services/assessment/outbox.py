import logging
from collections.abc import Awaitable, Callable
from uuid import UUID

from src.models import CheckRun
from src.repository.contract import CourseRepository

logger = logging.getLogger(__name__)


async def deliver_one(
    repo: CourseRepository,
    check_id: UUID,
    publish: Callable[[CheckRun], Awaitable[None]],
) -> None:
    async with repo.transaction(read_only=True):
        message = await repo.pending_check(check_id)

    if message is None:
        logger.info("stage=outbox check_id=%s outcome=skipped reason=not_pending", check_id)
        return

    logger.info(
        "stage=delivery check_id=%s submission_id=%s type=%s outcome=sending",
        check_id,
        message.submission_id,
        message.type,
    )
    await publish(message)

    async with repo.transaction():
        await repo.acknowledge(check_id)
    logger.info("stage=outbox check_id=%s outcome=published", check_id)
