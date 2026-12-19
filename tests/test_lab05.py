"""SQLite by default. TEST_DATABASE_URL may point to a dedicated empty PostgreSQL database."""

import asyncio
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr
from sqlalchemy import inspect
from src.app import create_app
from src.infrastructure.auth.demo import DemoTokens
from src.infrastructure.config import Settings
from src.models import CheckRun, CheckType, CourseCreate, GradeWrite, SubmissionStatus
from src.models.errors import ServiceError
from src.repository.database.models import Base
from src.repository.database.repository import SqlAlchemyRepository
from src.repository.database.session import create_engine
from src.services.assessment.checks import ChecksService
from src.services.assessment.grades import GradesService
from src.services.teaching.courses import CoursesService
from test_lab04 import prepare


def migrate(url: str, *args: str) -> None:
    subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        check=True,
        cwd=Path(__file__).parents[1],
        env={**os.environ, "DATABASE_URL": url},
    )


def test_migration_round_trip(tmp_path: Path) -> None:
    url = f"sqlite+aiosqlite:///{tmp_path}/revisions.db"

    async def indexes() -> set[str]:
        engine = create_engine(url)
        try:
            async with engine.connect() as conn:
                return await conn.run_sync(
                    lambda c: {i["name"] for i in inspect(c).get_indexes("assignments")}
                )
        finally:
            await engine.dispose()

    migrate(url, "upgrade", "head")
    assert "ix_assignments_course" in asyncio.run(indexes())
    migrate(url, "downgrade", "0001")
    assert "ix_assignments_course" not in asyncio.run(indexes())
    migrate(url, "upgrade", "head")
    migrate(url, "check")


def test_sql_scenarios(tmp_path: Path) -> None:
    url = os.getenv("TEST_DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path}/service.db")
    migrate(url, "upgrade", "head")
    config = Settings(
        demo_auth=True, jwt_secret=None, check_queue_url=None, database_url=SecretStr(url)
    )

    async def scenario() -> None:
        app = create_app(config)
        async with (
            app.router.lifespan_context(app),
            AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test/api/v1/",
                headers={"Authorization": "Bearer admin"},
            ) as api,
        ):
            repo = app.state.repo
            assert isinstance(repo, SqlAlchemyRepository)
            sid = await prepare(api)
            async with repo.transaction():
                submission = await repo.get_submission(sid)
                assert submission
                task = await repo.get_assignment(submission.assignment_id)
                assert task and task.starts_at.tzinfo
                cid = task.course_id
                assert len(await repo.list_submissions(task.id, submission.student_id)) == 3
                assert await repo.list_student_ids(cid) == [submission.student_id]
            admin = await DemoTokens(repo).validate("admin")
            with pytest.raises(ServiceError) as err:
                async with repo.transaction():
                    await repo.remove_enrollment(cid, submission.student_id)
                    await repo.add_enrollment(cid, submission.student_id)
                    await repo.add_enrollment(cid, submission.student_id)
            assert err.value.status == 409
            with pytest.raises(asyncio.CancelledError):
                async with repo.transaction():
                    await repo.remove_enrollment(cid, submission.student_id)
                    raise asyncio.CancelledError
            async with repo.transaction():
                assert await repo.is_enrolled(cid, submission.student_id)

            class BrokenOutbox(SqlAlchemyRepository):
                async def enqueue(self, check: CheckRun) -> None:
                    await super().enqueue(check)
                    await self.session.flush()
                    raise RuntimeError("failed after outbox insert")

            with pytest.raises(RuntimeError, match="failed after outbox insert"):
                await ChecksService(BrokenOutbox(repo.uow.engine)).start_check(
                    admin, sid, CheckType.CODE, uuid4()
                )
            async with repo.transaction(read_only=True):
                assert not await repo.list_checks(sid)
                assert not any(run.submission_id == sid for run in await repo.pending())
                original = await repo.get_submission(sid)
                assert original and original.status == SubmissionStatus.SUBMITTED
                assert not await repo.list_submissions(course_ids=set())
                assert not await repo.list_assignments(course_ids=set())
            grades = GradesService(repo)
            first = await grades.write_grade(admin, sid, GradeWrite(value=40))
            revised = await grades.write_grade(admin, sid, GradeWrite(value=80))
            assert first.id == revised.id
            key = uuid4()
            run, _ = await ChecksService(repo).start_check(admin, sid, CheckType.CODE, key)
        # New engine and application. All snapshots and the pending message must survive.
        app = create_app(config)
        async with app.router.lifespan_context(app):
            repo = app.state.repo
            assert (await GradesService(repo).get_grade(admin, sid)).value == 80
            assert await ChecksService(repo).start_check(admin, sid, CheckType.CODE, key) == (
                run,
                False,
            )
            async with repo.transaction():
                assert await repo.get_check(run.id) == run
                assert await repo.list_checks(sid) == [run]
                submission = await repo.get_submission(sid)
                assert submission and submission.status == SubmissionStatus.CHECKING
                assert run in await repo.pending()
                await repo.acknowledge(run.id)
            async with repo.transaction():
                assert run not in await repo.pending()
            async with repo.uow.engine.connect() as connection:
                tables = await connection.run_sync(lambda conn: inspect(conn).get_table_names())
                assert set(Base.metadata.tables) <= set(tables)

    asyncio.run(scenario())


def test_independent_sessions(tmp_path: Path) -> None:
    url = os.getenv("TEST_DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path}/concurrent.db")
    migrate(url, "upgrade", "head")

    async def scenario() -> None:
        engines = [create_engine(url), create_engine(url)]
        repos = [SqlAlchemyRepository(e) for e in engines]
        try:
            key = uuid4()
            admin = DemoTokens.actors["admin"]
            data = CourseCreate(title="Concurrent", description="Test", professor_id=uuid4())
            left, right = await asyncio.gather(
                *(CoursesService(repo).create_course(admin, data, key) for repo in repos)
            )
            assert left == right
            left.title = "Changed"
            async with repos[1].transaction():
                assert await repos[1].list_courses(professor_id=data.professor_id) == [right]
                await repos[1].delete_course(right.id)
            async with repos[0].transaction():
                assert await repos[0].get_course(right.id) is None
        finally:
            for engine in engines:
                await engine.dispose()

    asyncio.run(scenario())
