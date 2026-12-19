import os
import subprocess
import sys
from collections.abc import AsyncIterator, Iterator
from secrets import token_hex

import pytest
from httpx2 import ASGITransport, AsyncClient
from pydantic import SecretStr
from src.app import create_app
from src.infrastructure.config import Settings
from testcontainers.core.container import DockerContainer
from testcontainers.core.wait_strategies import ExecWaitStrategy


@pytest.fixture(scope="session")
def postgres() -> Iterator[str]:
    password = token_hex(16)
    db = DockerContainer("postgres:17-alpine").with_exposed_ports(5432)
    db.with_env("POSTGRES_PASSWORD", password)
    db.waiting_for(ExecWaitStrategy(["pg_isready", "-h", "127.0.0.1", "-U", "postgres"]))
    with db:
        host = db.get_container_host_ip()
        port = db.get_exposed_port(5432)
        url = f"postgresql+asyncpg://postgres:{password}@{host}:{port}/postgres"
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            env={**os.environ, "DATABASE_URL": url, "PYTHONPATH": "course-service"},
            check=True,
        )
        yield url


@pytest.fixture(scope="session")
def redis_url() -> Iterator[str]:
    redis = DockerContainer("redis:7-alpine").with_exposed_ports(6379)
    redis.waiting_for(ExecWaitStrategy(["redis-cli", "ping"]))
    with redis:
        yield f"redis://{redis.get_container_host_ip()}:{redis.get_exposed_port(6379)}"


@pytest.fixture(params=["memory", "postgres"])
def settings(request: pytest.FixtureRequest) -> Settings:
    sql = request.param == "postgres"
    return Settings(
        demo_auth=True,
        jwt_secret=None,
        webhook_secret=SecretStr(token_hex(32)),
        database_url=SecretStr(request.getfixturevalue("postgres")) if sql else None,
        redis_url=SecretStr(request.getfixturevalue("redis_url")) if sql else None,
        ip_rate_limit=1000,
        check_rate_limit=100,
    )


@pytest.fixture
async def api(settings: Settings) -> AsyncIterator[AsyncClient]:
    app = create_app(settings)
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test/api/v1/") as client,
    ):
        yield client
