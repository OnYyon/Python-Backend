import asyncio
import os
from collections.abc import Iterator
from uuid import uuid4

import pytest
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import create_async_engine
from src.infrastructure.config import Settings


async def execute_admin(url: URL, statement: str) -> None:
    engine = create_async_engine(url, isolation_level="AUTOCOMMIT")
    try:
        async with engine.connect() as connection:
            await connection.exec_driver_sql(statement)
    finally:
        await engine.dispose()


@pytest.fixture
def postgres_url() -> Iterator[str]:
    if server := os.getenv("TEST_DATABASE_URL"):
        admin = make_url(server)
    else:
        database = Settings().database_url
        if database is None:
            pytest.fail("Set TEST_DATABASE_URL or start PostgreSQL with the project .env")
        admin = make_url(database.get_secret_value())
        if admin.host not in {"127.0.0.1", "localhost", "::1"}:
            pytest.fail("Set TEST_DATABASE_URL for a dedicated PostgreSQL test server")

    if admin.drivername != "postgresql+asyncpg":
        pytest.fail("PostgreSQL with asyncpg is required")

    name = f"course_test_{uuid4().hex}"
    asyncio.run(execute_admin(admin, f"CREATE DATABASE {name}"))
    try:
        yield admin.set(database=name).render_as_string(hide_password=False)
    finally:
        asyncio.run(execute_admin(admin, f"DROP DATABASE {name}"))
