"""Run from the root with PYTHONPATH=course-service python scripts/lab05.py seed|measure."""

import argparse
import asyncio
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid5

from pydantic_core import Url
from sqlalchemy import event, select
from sqlalchemy.orm import selectinload
from src.infrastructure.config import get_settings
from src.infrastructure.database.models import AssignmentRow, CourseRow
from src.infrastructure.database.repository import SqlAlchemyRepository
from src.infrastructure.database.session import create_engine
from src.infrastructure.local import DemoTokens
from src.models import (
    Assignment,
    CheckRun,
    CheckStatus,
    CheckType,
    Course,
    CourseStatus,
    Grade,
    Submission,
    SubmissionStatus,
)
from src.repository.contract import IdempotencyRecord

NAMESPACE = UUID("d13b69ec-e9ec-4c6e-96a1-eace177b3100")
COURSES = [uuid5(NAMESPACE, f"course-{i}") for i in range(1, 11)]
STUDENT = DemoTokens.actors["student"].id
PROFESSOR = DemoTokens.actors["professor"].id


async def seed(repo: SqlAlchemyRepository) -> None:
    """One transaction. Existing demo courses and their edits are left untouched."""
    now = datetime.now(UTC)
    added = 0
    async with repo.transaction():
        for number, cid in enumerate(COURSES, 1):
            if await repo.get_course(cid) is not None:
                continue
            course = Course(
                id=cid,
                title=f"Python {number:02}",
                description="Учебный курс",
                professor_id=PROFESSOR,
                status=CourseStatus.PUBLISHED,
                created_at=now,
                updated_at=now,
            )
            await repo.save_course(course)
            await repo.add_enrollment(cid, STUDENT)
            task = Assignment(
                id=uuid5(cid, "task"),
                title="Лабораторная работа",
                description="Отправьте ссылку на репозиторий",
                course_id=cid,
                starts_at=now - timedelta(days=1),
                ends_at=now + timedelta(days=30),
                attempts_limit=3,
                created_at=now,
                updated_at=now,
            )
            await repo.save_assignment(task)
            added += 1
            if number == 1:
                await seed_result(repo, task, now)
    print(f"Added {added} courses. First demo course: {COURSES[0]}")


async def seed_result(repo: SqlAlchemyRepository, task: Assignment, now: datetime) -> None:
    submission = Submission(
        id=uuid5(task.id, "submission"),
        assignment_id=task.id,
        student_id=STUDENT,
        source_url=Url("https://example.org/python"),
        source_revision="v1",
        status=SubmissionStatus.CHECKED,
        submitted_at=now,
    )
    await repo.save_submission(submission)
    await repo.session.flush()
    run = CheckRun(
        id=uuid5(task.id, "run"),
        submission_id=submission.id,
        type=CheckType.CODE,
        status=CheckStatus.PASSED,
        score=95,
        created_at=now,
        completed_at=now,
        result={"demo": True},
    )
    await repo.save_check(run)
    await repo.save_grade(
        Grade(
            id=uuid5(task.id, "grade"),
            submission_id=submission.id,
            value=95,
            graded_by=PROFESSOR,
            comment="Демонстрационная оценка",
            created_at=now,
            updated_at=now,
        )
    )
    # Historical event: never send synthetic work to an external checker.
    queued = CheckRun(
        id=run.id,
        submission_id=submission.id,
        type=run.type,
        status=CheckStatus.QUEUED,
        created_at=now,
    )
    await repo.enqueue(queued)
    await repo.acknowledge(run.id)
    await repo.save_idempotency(
        (PROFESSOR, "check:CODE", uuid5(task.id, "key")),
        IdempotencyRecord(str(submission.id), queued),
    )


async def measure(repo: SqlAlchemyRepository) -> None:
    """Compare equivalent reads in fresh sessions, counting only SELECT statements."""
    engine = repo.uow.engine.sync_engine
    statements = []

    def count(
        _conn: object, _cursor: object, statement: str, _params: object, _ctx: object, _many: bool
    ) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", count)
    try:
        query = select(CourseRow).where(CourseRow.id.in_(COURSES))
        async with repo.transaction(read_only=True):
            rows = (await repo.session.scalars(query)).all()
            if len(rows) != len(COURSES):
                raise RuntimeError("Run seed before measure")
            before = {}
            for course in rows:
                tasks = await repo.session.scalars(
                    select(AssignmentRow).where(AssignmentRow.course_id == course.id)
                )
                before[course.id] = {task.id for task in tasks}
        slow = len(statements)
        statements.clear()
        async with repo.transaction(read_only=True):
            rows = (
                await repo.session.scalars(query.options(selectinload(CourseRow.assignments)))
            ).all()
            after = {row.id: {task.id for task in row.assignments} for row in rows}
        fast = len(statements)
        if before != after or (slow, fast) != (len(COURSES) + 1, 2):
            raise RuntimeError("Different results or unexpected query count")
        print(
            f"Courses: {len(rows)} | per-course SELECTs: {slow} | selectinload: {fast} | equal results: yes"
        )
        statements.clear()
        async with repo.transaction(read_only=True):
            grants = await repo.list_courses(
                student_id=STUDENT, course_ids=set(COURSES), status=CourseStatus.PUBLISHED
            )
        print(f"Student courses: {len(grants)} | EXISTS: {len(statements)} SELECT")
        if len(statements) != 1:
            raise RuntimeError("Student visibility introduced additional queries")
    finally:
        event.remove(engine, "before_cursor_execute", count)


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("seed", "measure"))
    args = parser.parse_args()
    secret = get_settings().database_url
    if not secret:
        parser.error("Set DATABASE_URL")
    engine = create_engine(secret.get_secret_value())
    try:
        repo = SqlAlchemyRepository(engine)
        await (seed(repo) if args.action == "seed" else measure(repo))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
