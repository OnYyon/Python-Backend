import asyncio
import logging
import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, suppress
from time import time
from typing import Annotated
from uuid import UUID

import httpx2
from fastapi import FastAPI, Header, HTTPException
from pydantic import AnyHttpUrl, Field, SecretStr
from pydantic_settings import BaseSettings
from redis.asyncio import Redis
from redis.exceptions import RedisError

from mock_checker.delivery import PENDING, CheckCommand, deliver, enqueue

logger = logging.getLogger("uvicorn.error")


class Settings(BaseSettings):
    webhook_secret: SecretStr = Field(min_length=32)
    mock_redis_url: SecretStr
    mock_webhook_url: AnyHttpUrl
    mock_checker_delay: float = Field(default=3, ge=0, le=600)
    mock_checker_fail: bool = False


async def process_pending(
    redis: Redis,
    client: httpx2.AsyncClient,
    settings: Settings,
) -> None:
    keys = await redis.zrangebyscore(PENDING, "-inf", time(), start=0, num=20)
    for key in keys:
        check_id = key.decode().rsplit(":", 1)[-1]
        body = await redis.execute_command("HGET", key, "result")
        if body is None:
            logger.warning("stage=webhook check_id=%s reason=result_missing", check_id)
            await redis.zrem(PENDING, key)
            continue

        try:
            await deliver(
                client,
                str(settings.mock_webhook_url),
                settings.webhook_secret.get_secret_value(),
                body,
            )
        except httpx2.HTTPError as error:
            logger.warning(
                "stage=webhook check_id=%s reason=%s retry_in_s=5",
                check_id,
                f"http_{error.response.status_code}"
                if isinstance(error, httpx2.HTTPStatusError)
                else type(error).__name__,
            )
            await redis.zadd(PENDING, {key: time() + 5}, xx=True)
            continue

        async with redis.pipeline() as pipe:
            pipe.zrem(PENDING, key)
            pipe.expire(key, 86400)
            await pipe.execute()

        logger.info("stage=webhook check_id=%s outcome=delivered", check_id)


async def run(redis: Redis, settings: Settings) -> None:
    async with httpx2.AsyncClient(timeout=5, trust_env=False) as client:
        while True:
            try:
                await process_pending(redis, client, settings)
            except RedisError:
                logger.exception("Redis unavailable")
                await asyncio.sleep(2)

            await asyncio.sleep(0.25)


def create_app(settings: Settings) -> FastAPI:
    redis = Redis.from_url(settings.mock_redis_url.get_secret_value())

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
        async with redis:
            sender = asyncio.create_task(run(redis, settings))
            try:
                yield
            finally:
                sender.cancel()
                with suppress(asyncio.CancelledError):
                    await sender

    app = FastAPI(title="Mock Checker", lifespan=lifespan)

    @app.post("/checks", status_code=202)
    async def accept(
        command: CheckCommand,
        idempotency_key: Annotated[UUID, Header(alias="Idempotency-Key")],
    ) -> dict[str, UUID]:
        if command.id != idempotency_key:
            logger.warning("stage=accept check_id=%s reason=idempotency_key_mismatch", command.id)
            raise HTTPException(400, "Idempotency key must match check ID")

        status = await enqueue(
            redis,
            command,
            settings.mock_checker_delay,
            settings.mock_checker_fail,
        )
        if status < 0:
            logger.warning("stage=accept check_id=%s reason=payload_conflict", command.id)
            raise HTTPException(409, "Check ID was reused with a different payload")

        logger.info(
            "stage=accept check_id=%s type=%s outcome=%s delay_s=%s simulate_failure=%s",
            command.id,
            command.type,
            "queued" if status else "duplicate",
            settings.mock_checker_delay,
            settings.mock_checker_fail,
        )
        return {"check_id": command.id}

    return app


def application() -> FastAPI:
    settings = Settings(
        webhook_secret=SecretStr(os.environ["WEBHOOK_SECRET"]),
        mock_redis_url=SecretStr(os.environ["MOCK_REDIS_URL"]),
        mock_webhook_url=AnyHttpUrl(os.environ["MOCK_WEBHOOK_URL"]),
    )
    return create_app(settings)
