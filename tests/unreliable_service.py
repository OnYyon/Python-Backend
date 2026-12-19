import asyncio
import os
import random
import signal
import sys
import time
from collections.abc import AsyncIterator

from fastapi import FastAPI, Request, Response
from fastapi.responses import StreamingResponse

app = FastAPI()


async def unstable_stream(delay: int) -> AsyncIterator[bytes]:
    yield b"1" * 1000
    yield b"2" * 1000
    await asyncio.sleep(delay)
    raise ConnectionResetError


@app.get("/")
async def unstable(
    status_code: int = 200,
    delay: int = 0,
    bet_on_fail: float = 0,
    broken_content: bool = False,
    broken_stream: bool = False,
    shutdown: bool = False,
) -> Response:
    if delay:
        time.sleep(delay)
    if bet_on_fail and random.random() < bet_on_fail:
        sys.exit()
    if broken_content:
        return Response(status_code=status_code, headers={"Content-Length": "1"})
    if broken_stream:
        return StreamingResponse(unstable_stream(delay))
    if shutdown:
        await asyncio.sleep(delay)
        os.kill(os.getpid(), signal.SIGTERM)

    return Response(status_code=status_code)


@app.post("/checks", status_code=202)
async def accept_check(request: Request) -> Response:
    message = await request.json()
    if message["id"] != request.headers.get("Idempotency-Key"):
        return Response(status_code=400)
    return Response(status_code=202)
