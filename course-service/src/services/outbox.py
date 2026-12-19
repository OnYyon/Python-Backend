"""Single consumer. A publisher must deduplicate repeated deliveries by run.id."""

from collections.abc import Awaitable, Callable

from src.models import CheckRun
from src.repository.contract import CourseRepository


async def dispatch_pending(
    repo: CourseRepository, publish: Callable[[CheckRun], Awaitable[None]]
) -> None:
    async with repo.transaction():
        pending = await repo.pending()
    for message in pending:
        await publish(message)
        async with repo.transaction():
            await repo.acknowledge(message.id)
