import logging
from uuid import UUID, uuid4

from pydantic import ValidationError
from redis.asyncio import Redis
from redis.exceptions import RedisError

from src.models import Assignment

logger = logging.getLogger(__name__)

STORE_IF_CURRENT = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
    return redis.call('SET', KEYS[1], ARGV[2], 'EX', ARGV[3])
end
"""


def assignment_key(assignment_id: UUID) -> str:
    return f"course:v1:assignment:{assignment_id}"


class AssignmentCache:
    def __init__(self, client: Redis, ttl: int) -> None:
        self.client = client
        self.ttl = ttl

    async def lookup(self, assignment_id: UUID) -> tuple[Assignment | None, str | None]:
        if not self.ttl:
            return None, None

        key = assignment_key(assignment_id)
        token = f"loading:{uuid4()}"
        try:
            value = await self.client.set(
                key,
                token,
                nx=True,
                get=True,
                ex=min(5, self.ttl),
            )
            if value is None:
                return None, token
            if value.startswith("loading:"):
                return None, None

            item = Assignment.model_validate_json(value)
            if item.id == assignment_id:
                return item, None
        except RedisError, ValidationError, UnicodeError:
            logger.warning("Assignment cache read failed")

        return None, None

    async def store(self, item: Assignment, token: str) -> None:
        try:
            await self.client.execute_command(
                "EVAL",
                STORE_IF_CURRENT,
                1,
                assignment_key(item.id),
                token,
                item.model_dump_json(),
                self.ttl,
            )
        except RedisError:
            logger.warning("Assignment cache write failed")

    async def invalidate(self, assignment_id: UUID) -> None:
        try:
            await self.client.delete(assignment_key(assignment_id))
        except RedisError:
            logger.warning("Assignment invalidation failed for %s", assignment_id)
