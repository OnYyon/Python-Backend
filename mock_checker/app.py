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
        body = await redis.execute_command("HGET", key, "result")
        if body is None:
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
            logger.warning("Webhook %s failed: %s", key, error)
            await redis.zadd(PENDING, {key: time() + 5}, xx=True)
            continue

        async with redis.pipeline() as pipe:
            pipe.zrem(PENDING, key)
            pipe.expire(key, 86400)
            await pipe.execute()

        logger.info("Delivered result for %s", key)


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
            raise HTTPException(400, "Idempotency key must match check ID")

        status = await enqueue(
            redis,
            command,
            settings.mock_checker_delay,
            settings.mock_checker_fail,
        )
        if status < 0:
            raise HTTPException(409, "Check ID was reused with a different payload")

        return {"check_id": command.id}

    return app


def application() -> FastAPI:
    settings = Settings(
        webhook_secret=SecretStr(os.environ["WEBHOOK_SECRET"]),
        mock_redis_url=SecretStr(os.environ["MOCK_REDIS_URL"]),
        mock_webhook_url=AnyHttpUrl(os.environ["MOCK_WEBHOOK_URL"]),
    )
    return create_app(settings)
