from collections.abc import Awaitable, Callable
from uuid import UUID

from src.models import CheckRun
from src.repository.contract import CourseRepository


async def deliver_one(
    repo: CourseRepository,
    check_id: UUID,
    publish: Callable[[CheckRun], Awaitable[None]],
) -> None:
    async with repo.transaction(read_only=True):
        message = await repo.pending_check(check_id)

    if message is None:
        return

    await publish(message)

    async with repo.transaction():
        await repo.acknowledge(check_id)
