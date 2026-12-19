import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.exc import OperationalError

from src.infrastructure.celery.app import app
from src.infrastructure.config import get_settings
from src.repository.database.models import OutboxRow
from src.repository.database.session import create_engine


async def delete_published(url: str, cutoff: datetime) -> int:
    expired = delete(OutboxRow).where(OutboxRow.published_at < cutoff)

    engine = create_engine(url)
    try:
        async with engine.begin() as connection:
            result = await connection.execute(expired)
            return result.rowcount
    finally:
        await engine.dispose()


@app.task(
    name="course.cleanup_outbox",
    acks_late=True,
    autoretry_for=(OperationalError, OSError, TimeoutError),
    retry_backoff=2,
    retry_jitter=False,
    max_retries=3,
)
def cleanup_outbox() -> int:
    config = get_settings()
    if config.database_url is None:
        raise RuntimeError("Outbox cleanup requires DATABASE_URL")

    cutoff = datetime.now(UTC) - timedelta(days=config.outbox_retention_days)
    url = config.database_url.get_secret_value()
    return asyncio.run(delete_published(url, cutoff))
