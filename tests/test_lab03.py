import asyncio
import secrets
from datetime import UTC, datetime
from pathlib import Path
from time import time
from uuid import uuid4

import httpx
import jwt
import pytest
import yaml
from openapi_spec_validator import validate
from pydantic import AnyHttpUrl, SecretStr, ValidationError
from src.app import create_app
from src.infrastructure.checks import CheckPublisher
from src.infrastructure.config import Settings
from src.infrastructure.http.resilience import TransientError
from src.models import CheckRun, CheckStatus, CheckType
from src.repository.memory import MemoryRepository
from src.services.assessment.outbox import dispatch_pending


def test_openapi_operations() -> None:
    contract = yaml.safe_load((Path(__file__).parents[1] / "docs/openapi.yml").read_text())
    actual = create_app().openapi()
    validate(contract)
    validate(actual)
    assert set(actual["paths"]) == {*contract["paths"], "/service/"}
    for path, methods in contract["paths"].items():
        live = actual["paths"][path]
        assert set(live) == set(methods) - {"parameters"}
        for method, operation in live.items():
            assert set(operation["responses"]) == set(methods[method]["responses"])
            for code, response in operation["responses"].items():
                if int(code) >= 400:
                    name = response["$ref"].split("/")[-1]
                    assert (
                        "application/problem+json"
                        in actual["components"]["responses"][name]["content"]
                    )


def test_signed_tokens() -> None:
    secret = secrets.token_hex(32)
    config = Settings(jwt_secret=SecretStr(secret), demo_auth=False, database_url=None)
    claims = {
        "sub": str(uuid4()),
        "role": "ADMIN",
        "course_ids": [],
        "exp": int(time()) + 600,
        "iss": config.jwt_issuer,
        "aud": config.jwt_audience,
    }
    with pytest.raises(ValidationError):
        Settings(jwt_secret=SecretStr(secret), demo_auth=True)

    async def scenario() -> None:
        app = create_app(config)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as api:
            path = "/api/v1/courses"
            missing = await api.get(path)
            assert missing.status_code == 401 and missing.json()["code"] == "TOKEN_MISSING"
            assert missing.headers["www-authenticate"] == "Bearer"
            invalid = [
                "admin",
                jwt.encode({k: v for k, v in claims.items() if k != "course_ids"}, secret),
                jwt.encode(claims, secrets.token_hex(32)),
                jwt.encode(claims, secret, algorithm="HS384"),
            ]
            for change in (
                {"exp": 1},
                {"role": "UNKNOWN"},
                {"course_ids": "*"},
                {"course_ids": ["invalid"]},
                {"course_ids": [1]},
                {"sub": "abc"},
                {"iss": "wrong"},
                {"aud": "wrong"},
                {"exp": None},
            ):
                invalid.append(jwt.encode({**claims, **change}, secret))
            for token in invalid:
                result = await api.get(path, headers={"Authorization": f"Bearer {token}"})
                assert result.status_code == 401 and result.json()["code"] == "TOKEN_INVALID"
            valid = jwt.encode(claims, secret)
            result = await api.post(
                path,
                headers={"Authorization": f"Bearer {valid}", "Idempotency-Key": str(uuid4())},
                json={"title": "Test", "description": "Example", "professor_id": str(uuid4())},
            )
            assert result.status_code == 201

    asyncio.run(scenario())


@pytest.mark.parametrize("limit", [1, 2])
def test_check_delivery(limit: int) -> None:
    async def scenario() -> None:
        repo = MemoryRepository()
        runs = [
            CheckRun(
                id=uuid4(),
                submission_id=uuid4(),
                type=CheckType.CODE,
                status=CheckStatus.QUEUED,
                created_at=datetime.now(UTC),
            )
            for _ in range(3)
        ]
        async with repo.transaction():
            for run in runs:
                await repo.enqueue(run)
        active = peak = 0

        async def handler(request: httpx.Request) -> httpx.Response:
            nonlocal active, peak
            assert not repo.lock.locked()
            run = CheckRun.model_validate_json(request.content)
            assert request.headers["Idempotency-Key"] == str(run.id)
            active += 1
            peak = max(active, peak)
            try:
                await asyncio.sleep(1 if run.id == runs[0].id else 0.005)
                return httpx.Response(202)
            finally:
                active -= 1

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            settings = Settings(
                check_queue_url=AnyHttpUrl("https://example.test/checks"),
                check_timeout=0.15,
                check_retries=0,
                check_concurrency=limit,
            )
            publisher = CheckPublisher(client, settings)
            with pytest.raises(TransientError) as failure:
                await dispatch_pending(repo, publisher.publish, concurrency=limit)
            assert isinstance(failure.value.__cause__, TimeoutError)
        assert peak == limit and active == 0
        async with repo.transaction():
            assert await repo.pending() == runs[:1]

    asyncio.run(scenario())


def test_check_sender_lifecycle(monkeypatch: pytest.MonkeyPatch) -> None:
    started = asyncio.Event()
    stopped = asyncio.Event()

    async def relay(_repo: MemoryRepository, _settings: Settings) -> None:
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            stopped.set()

    async def scenario() -> None:
        monkeypatch.setattr("src.app.relay_checks", relay)
        app = create_app(Settings(check_queue_url=None))
        async with app.router.lifespan_context(app):
            await asyncio.sleep(0)
            assert not started.is_set()
        monkeypatch.setenv("CHECK_QUEUE_URL", "http://127.0.0.1:8001/checks")
        app = create_app(Settings())
        async with app.router.lifespan_context(app):
            await asyncio.wait_for(started.wait(), 1)
        assert stopped.is_set()

    asyncio.run(scenario())
