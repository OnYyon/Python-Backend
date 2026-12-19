import asyncio
import hmac
import json
import secrets
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from pydantic import AnyHttpUrl, SecretStr
from src.app import create_app
from src.infrastructure.checks import CheckPublisher
from src.infrastructure.config import Settings
from src.infrastructure.http.resilience import CircuitOpenError, ReliableHttp, TransientError
from src.models import CheckRun, CheckStatus, CheckType
from src.repository.memory import MemoryRepository
from src.services.assessment.outbox import dispatch_pending
from test_lab04 import key, prepare

SECRET = secrets.token_hex(32)
WEBHOOK = "webhooks/checks"


@pytest.fixture
def external_service() -> Iterator[str]:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}/"
        process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "unreliable_service:app",
                "--fd",
                str(sock.fileno()),
                "--log-level",
                "critical",
            ],
            pass_fds=(sock.fileno(),),
            cwd=Path(__file__).parent,
        )

        try:
            with httpx.Client(timeout=0.5, trust_env=False) as client:
                for _ in range(100):
                    if process.poll() is not None:
                        pytest.fail("Test server exited during startup")
                    try:
                        if client.get(url).status_code == 200:
                            break
                    except httpx.TransportError:
                        time.sleep(0.05)
                else:
                    pytest.fail("Test server failed to start")
            sock.close()
            yield url
        finally:
            process.terminate()
            process.wait(timeout=5)


def test_network_failures(external_service: str) -> None:
    async def scenario() -> None:
        settings = Settings(
            check_timeout=0.3,
            check_failure_threshold=10,
            check_retries=0,
        )
        async with httpx.AsyncClient(trust_env=False) as client:
            http = ReliableHttp(client, settings)
            for query in (
                "status_code=500",
                "bet_on_fail=1",
                "broken_content=true",
                "broken_stream=true",
                "delay=1",
            ):
                request = httpx.Request("GET", external_service + "?" + query)
                with pytest.raises(TransientError) as error:
                    await http.send(request)
                if query.startswith("broken"):
                    assert isinstance(error.value.__cause__, httpx.RemoteProtocolError)
                if query == "delay=1":
                    assert isinstance(error.value.__cause__, TimeoutError)

    asyncio.run(scenario())


def test_service_shutdown(external_service: str) -> None:
    async def scenario() -> None:
        settings = Settings(check_retries=0, check_timeout=1)
        async with httpx.AsyncClient(trust_env=False) as client:
            http = ReliableHttp(client, settings)
            request = httpx.Request("GET", external_service + "?shutdown=true")
            await http.send(request)
            for _ in range(50):
                await asyncio.sleep(0.02)
                try:
                    await http.send(httpx.Request("GET", external_service))
                except TransientError:
                    return
            pytest.fail("No network failure after shutdown")

    asyncio.run(scenario())


def test_retry_and_recovery(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = 100.0
    monkeypatch.setattr("src.infrastructure.http.resilience.monotonic", lambda: clock)

    async def scenario() -> None:
        nonlocal clock
        repo = MemoryRepository()
        run = CheckRun(
            id=uuid4(),
            submission_id=uuid4(),
            type=CheckType.CODE,
            status=CheckStatus.QUEUED,
            created_at=datetime.now(UTC),
        )
        async with repo.transaction():
            await repo.enqueue(run)

        codes = iter([503, 429, 202, 400])
        calls = []

        def handler(request: httpx.Request) -> httpx.Response:
            assert request.method == "POST"
            assert request.headers["Idempotency-Key"] == str(run.id)
            assert CheckRun.model_validate_json(request.content) == run
            calls.append(request)
            return httpx.Response(next(codes))

        settings = Settings(
            check_queue_url=AnyHttpUrl("https://example.test/checks"),
            check_failure_threshold=1,
            check_retries=1,
            check_backoff=0.001,
            check_cooldown=0.05,
        )
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            publisher = CheckPublisher(client, settings)
            with pytest.raises(TransientError):
                await dispatch_pending(repo, publisher.publish)
            with pytest.raises(CircuitOpenError):
                await dispatch_pending(repo, publisher.publish)
            assert len(calls) == 2

            async with repo.transaction():
                assert await repo.pending() == [run]

            clock += settings.check_cooldown
            await dispatch_pending(repo, publisher.publish)
            async with repo.transaction():
                assert await repo.pending() == []

            with pytest.raises(httpx.HTTPStatusError):
                await publisher.publish(run)
            assert len(calls) == 4

    asyncio.run(scenario())


def signed(body: bytes, age: int = 0) -> dict[str, str]:
    timestamp = str(int(time.time()) - age)
    message = timestamp.encode() + b"." + body
    digest = hmac.new(SECRET.encode(), message, "sha256").hexdigest()
    return {
        "Content-Type": "application/json",
        "X-Timestamp": timestamp,
        "X-Signature": f"sha256={digest}",
    }


def test_webhook() -> None:
    async def scenario() -> None:
        repo = MemoryRepository()
        config = Settings(demo_auth=True, jwt_secret=None, webhook_secret=SecretStr(SECRET))
        app = create_app(config, repository=repo)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test/api/v1/",
            headers={"Authorization": "Bearer admin"},
        ) as api:
            path = f"submissions/{await prepare(api)}"
            api.headers["Authorization"] = "Bearer professor"
            runs = [
                (await api.post(f"{path}/checks/{kind}", headers=key())).json()
                for kind in ("code", "similarity")
            ]
            del api.headers["Authorization"]
            event = {"check_id": runs[0]["id"], "passed": True, "score": 90, "result": {}}
            body = json.dumps(event).encode()
            other = json.dumps({**event, "passed": False}).encode()

            async def post(payload: bytes, headers: dict[str, str]) -> int:
                response = await api.post(WEBHOOK, content=payload, headers=headers)
                return response.status_code

            config.webhook_secret = None
            assert await post(body, signed(body)) == 401
            config.webhook_secret = SecretStr(SECRET)
            assert await post(other, signed(body)) == 401
            assert await post(body, signed(body, 601)) == 401
            assert await post(body, signed(body, -601)) == 401
            unknown = json.dumps({**event, "check_id": str(uuid4())}).encode()
            assert await post(unknown, signed(unknown)) == 404

            assert await post(body, signed(body)) == 204
            async with repo.transaction():
                assert len(await repo.pending()) == 1

            assert await post(body, signed(body)) == 204
            assert await post(other, signed(other)) == 409
            api.headers["Authorization"] = "Bearer professor"
            assert (await api.get(path)).json()["status"] == "CHECKING"

            failed = json.dumps({**event, "check_id": runs[1]["id"], "passed": False}).encode()
            assert await post(failed, signed(failed)) == 204
            assert (await api.get(path)).json()["status"] == "FAILED"
            async with repo.transaction():
                assert not await repo.pending()

    asyncio.run(scenario())


def test_webhook_after_restart(postgres_url: str) -> None:
    from test_lab05 import migrate

    migrate(postgres_url, "upgrade", "head")
    settings = Settings(
        database_url=SecretStr(postgres_url),
        webhook_secret=SecretStr(SECRET),
        check_queue_url=None,
        demo_auth=True,
        jwt_secret=None,
    )

    async def scenario() -> None:
        app = create_app(settings)
        base = "http://test/api/v1/"
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app),
                base_url=base,
                headers={"Authorization": "Bearer admin"},
            ) as api,
        ):
            path = f"submissions/{await prepare(api)}"
            api.headers["Authorization"] = "Bearer professor"
            run = (await api.post(path + "/checks/code", headers=key())).json()
            body = json.dumps(
                {
                    "check_id": run["id"],
                    "passed": True,
                    "score": 99,
                    "result": {},
                }
            ).encode()

            async def deliver() -> int:
                response = await api.post(WEBHOOK, content=body, headers=signed(body))
                return response.status_code

            assert await asyncio.gather(deliver(), deliver()) == [204, 204]
            original = (await api.get(path + "/checks")).json()
            assert original[0]["completed_at"]
            assert original[0]["status"] == "PASSED"

        restarted = create_app(settings)
        async with (
            restarted.router.lifespan_context(restarted),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=restarted),
                base_url=base,
            ) as api,
        ):
            assert await deliver() == 204
            api.headers["Authorization"] = "Bearer professor"
            assert (await api.get(path + "/checks")).json() == original
            assert (await api.get(path)).json()["status"] == "CHECKED"

    asyncio.run(scenario())


def test_bulkhead() -> None:
    async def scenario() -> None:
        active = peak = 0

        async def handler(_request: httpx.Request) -> httpx.Response:
            nonlocal active, peak
            active += 1
            peak = max(active, peak)
            await asyncio.sleep(0)
            active -= 1
            return httpx.Response(200)

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            http = ReliableHttp(client, Settings(check_concurrency=2))
            requests = [httpx.Request("GET", "http://test/") for _ in range(6)]
            await asyncio.gather(*(http.send(request) for request in requests))
            assert peak == 2

    asyncio.run(scenario())


def test_relay_http(external_service: str) -> None:
    async def scenario() -> None:
        repo = MemoryRepository()
        run = CheckRun(
            id=uuid4(),
            submission_id=uuid4(),
            type=CheckType.CODE,
            status=CheckStatus.QUEUED,
            created_at=datetime.now(UTC),
        )
        async with repo.transaction():
            await repo.enqueue(run)

        settings = Settings(
            check_queue_url=AnyHttpUrl(external_service + "checks"),
            check_poll_interval=0.05,
        )
        app = create_app(settings, repository=repo)
        async with app.router.lifespan_context(app), asyncio.timeout(3):
            while True:
                async with repo.transaction(read_only=True):
                    if not await repo.pending():
                        break
                await asyncio.sleep(0.01)

    asyncio.run(scenario())
