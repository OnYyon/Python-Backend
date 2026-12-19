"""One consumer per repository. Recipients deduplicate by run.id."""

import asyncio
from collections.abc import Awaitable, Callable
from itertools import batched

from src.models import CheckRun
from src.repository.contract import CourseRepository


async def dispatch_pending(
    repo: CourseRepository,
    publish: Callable[[CheckRun], Awaitable[None]],
    *,
    concurrency: int = 1,
) -> None:
    async with repo.transaction(read_only=True):
        pending = await repo.pending()

    failures = []
    for batch in batched(pending, concurrency, strict=False):
        results = await asyncio.gather(
            *(publish(run) for run in batch),
            return_exceptions=True,
        )

        for message, result in zip(batch, results, strict=True):
            if isinstance(result, Exception):
                result.add_note(f"Check {message.id}")
                failures.append(result)
            elif isinstance(result, BaseException):
                raise result
            else:
                async with repo.transaction():
                    await repo.acknowledge(message.id)

    if len(failures) == 1:
        raise failures[0]

    if failures:
        raise ExceptionGroup("Check delivery failures", failures)
