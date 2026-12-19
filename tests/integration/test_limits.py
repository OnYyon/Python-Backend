from uuid import uuid4

from redis.asyncio import Redis
from src.infrastructure.redis.limits import FixedWindowLimit


async def test_workers_share_limit(redis_url: str) -> None:
    user = str(uuid4())
    async with Redis.from_url(redis_url) as redis:
        first = FixedWindowLimit(redis, 1, 60, namespace="tests")
        second = FixedWindowLimit(redis, 1, 60, namespace="tests")
        assert await first.retry_after(user) == 0
        assert 0 < await second.retry_after(user) <= 60
        assert await second.retry_after(str(uuid4())) == 0
