import logging
from collections import Counter
from time import time

from redis.asyncio import Redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)


class FixedWindowLimit:
    def __init__(
        self,
        client: Redis | None,
        limit: int,
        window: int,
        *,
        namespace: str,
    ) -> None:
        self.namespace = namespace
        self.client = client
        self.limit = limit
        self.window = window
        self.bucket = -1
        self.local: Counter[str] = Counter()

    async def retry_after(self, identity: str) -> int:
        bucket, elapsed = divmod(int(time()), self.window)
        remaining = self.window - elapsed
        if self.client is not None:
            key = f"course:v1:{self.namespace}:{identity}:{bucket}"
            try:
                async with self.client.pipeline(transaction=True) as pipe:
                    pipe.incr(key)
                    pipe.expire(key, remaining)
                    count, _ = await pipe.execute()
                return remaining if count > self.limit else 0
            except RedisError:
                logger.warning("Using process-local %s limits", self.namespace)

        if self.bucket != bucket:
            self.local.clear()
            self.bucket = bucket

        self.local[identity] += 1
        return remaining if self.local[identity] > self.limit else 0
