import hmac
import json
from time import time
from typing import Literal
from uuid import UUID

import httpx2
from pydantic import AwareDatetime, BaseModel
from redis.asyncio import Redis

PENDING = "mock-checker:pending"

ENQUEUE = """
local existing = redis.call('HGET', KEYS[1], 'command')
if existing then
    if existing == ARGV[1] then return 0 end
    return -1
end
redis.call('HSET', KEYS[1], 'command', ARGV[1], 'result', ARGV[3])
redis.call('ZADD', KEYS[2], ARGV[2], KEYS[1])
return 1
"""


class CheckCommand(BaseModel):
    id: UUID
    submission_id: UUID
    type: Literal["CODE", "SIMILARITY"]
    status: Literal["QUEUED"]
    created_at: AwareDatetime


def result_body(command: CheckCommand, fail: bool) -> bytes:
    if command.type == "CODE":
        score = 40 if fail else 100
        details = {"tests_total": 10, "tests_passed": score // 10}
    else:
        similarity = 85 if fail else 10
        score = 100 - similarity
        details = {"similarity_percent": similarity}

    return json.dumps(
        {
            "check_id": str(command.id),
            "passed": not fail,
            "score": score,
            "result": {"mock": True, **details},
        }
    ).encode()


async def enqueue(
    redis: Redis,
    command: CheckCommand,
    delay: float,
    fail: bool,
) -> int:
    status = await redis.execute_command(
        "EVAL",
        ENQUEUE,
        2,
        f"mock-checker:job:{command.id}",
        PENDING,
        command.model_dump_json(),
        time() + delay,
        result_body(command, fail),
    )
    if not isinstance(status, int):
        raise RuntimeError("Missing Redis acknowledgement")

    return status


async def deliver(
    client: httpx2.AsyncClient,
    url: str,
    secret: str,
    body: bytes,
) -> None:
    timestamp = str(int(time()))
    message = timestamp.encode() + b"." + body
    digest = hmac.new(secret.encode(), message, "sha256").hexdigest()
    response = await client.post(
        url,
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-Timestamp": timestamp,
            "X-Signature": f"sha256={digest}",
        },
    )
    response.raise_for_status()
    if response.status_code != 204:
        raise httpx2.HTTPError("Expected HTTP 204")
