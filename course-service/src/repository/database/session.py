"""One session per use case, never shared between asyncio tasks."""

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from contextvars import ContextVar

from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm.exc import StaleDataError

from src.models.errors import ServiceError

READ_ONLY_TRANSACTION = text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
WRITE_LOCK = text("SELECT pg_advisory_xact_lock(505004)")

type ActiveSession = tuple[asyncio.Task | None, AsyncSession]


def create_engine(url: str) -> AsyncEngine:
    return create_async_engine(url, pool_pre_ping=True, hide_parameters=True)


class SqlUnitOfWork:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine
        self.factory = async_sessionmaker(engine, expire_on_commit=False)
        self._active: ContextVar[ActiveSession | None] = ContextVar(
            "active_session",
            default=None,
        )

    @property
    def session(self) -> AsyncSession:
        active = self._active.get()
        if active is None or active[0] is not asyncio.current_task():
            raise RuntimeError("Persistence requires a transaction in this task")

        return active[1]

    @asynccontextmanager
    async def transaction(self, *, read_only: bool = False) -> AsyncGenerator[None]:
        if self._active.get() is not None:
            raise RuntimeError("Nested transactions are unsupported")

        statement = READ_ONLY_TRANSACTION if read_only else WRITE_LOCK

        try:
            async with self.factory.begin() as session:
                await session.execute(statement)

                with self._active.set((asyncio.current_task(), session)):
                    yield

        except (IntegrityError, StaleDataError) as exc:
            raise ServiceError(
                409,
                "DATA_CONFLICT",
                "A constraint or concurrent update prevented this change",
            ) from exc
        except DBAPIError as exc:
            if getattr(exc.orig, "sqlstate", None) in {"40001", "40P01"}:
                raise ServiceError(
                    409,
                    "CONCURRENT_UPDATE",
                    "Retry the transaction",
                ) from exc
            raise
