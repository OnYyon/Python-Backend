"""Migrations use the same DATABASE_URL as Course Service."""

import asyncio
import logging

from alembic import context
from sqlalchemy import Connection, pool
from sqlalchemy.ext.asyncio import create_async_engine
from src.infrastructure.config import get_settings
from src.infrastructure.database.models import Base

logging.basicConfig()
logging.getLogger("alembic").setLevel(logging.INFO)
secret = get_settings().database_url
if secret is None:
    raise RuntimeError("Set DATABASE_URL before running Alembic")
url = secret.get_secret_value()


def migrate(connection: Connection | None = None) -> None:
    context.configure(
        connection=connection,
        url=url,
        target_metadata=Base.metadata,
        literal_binds=connection is None,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def online() -> None:
    engine = create_async_engine(url, poolclass=pool.NullPool)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(migrate)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    migrate()
else:
    asyncio.run(online())
