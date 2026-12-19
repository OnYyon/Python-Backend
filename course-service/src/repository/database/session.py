"""One session per use case, never shared between asyncio tasks."""

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from contextvars import ContextVar

from sqlalchemy import event, text
from sqlalchemy.engine.interfaces import DBAPIConnection
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm.exc import StaleDataError

from src.models.errors import ServiceError


def create_engine(url: str) -> AsyncEngine:
    engine = create_async_engine(url, pool_pre_ping=True, hide_parameters=True)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine.sync_engine, "connect")
        def enable_foreign_keys(connection: DBAPIConnection, _record: object) -> None:
            cursor = connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys=ON")
            finally:
                cursor.close()

    return engine


class SqlUnitOfWork:
    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine
        self.factory = async_sessionmaker(engine, expire_on_commit=False)
        self._active: ContextVar[tuple[asyncio.Task | None, AsyncSession] | None] = ContextVar(
            "active_session", default=None
        )
        self._sqlite_lock = asyncio.Lock()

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
        sqlite = self.engine.dialect.name == "sqlite"
        if sqlite:
            await self._sqlite_lock.acquire()
        try:
            async with self.factory.begin() as session:
                if sqlite:
                    await session.execute(text("BEGIN" if read_only else "BEGIN IMMEDIATE"))
                elif read_only:
                    await session.execute(
                        text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                    )
                else:
                    # Serialize read-check-write sequences across application workers.
                    await session.execute(text("SELECT pg_advisory_xact_lock(505004)"))
                token = self._active.set((asyncio.current_task(), session))
                try:
                    yield
                finally:
                    self._active.reset(token)
        except (IntegrityError, StaleDataError) as exc:
            raise ServiceError(
                409, "DATA_CONFLICT", "A constraint or concurrent update prevented this change"
            ) from exc
        except DBAPIError as exc:
            if getattr(exc.orig, "sqlstate", None) in {"40001", "40P01"}:
                raise ServiceError(409, "CONCURRENT_UPDATE", "Retry the transaction") from exc
            raise
        finally:
            if sqlite:
                self._sqlite_lock.release()
