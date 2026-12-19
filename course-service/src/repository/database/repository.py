from collections.abc import Set
from datetime import UTC, datetime
from uuid import UUID

from pydantic_core import Url
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from src.models import Assignment, CheckRun, Course, CourseStatus, Grade, Submission
from src.models.common import Schema
from src.repository.contract import (
    CourseRepository,
    IdempotencyIdentity,
    IdempotencyRecord,
    UnitOfWork,
)
from src.repository.database.models import (
    AssignmentRow,
    CheckRow,
    CourseRow,
    EnrollmentRow,
    GradeRow,
    IdempotencyRow,
    OutboxRow,
    SubmissionRow,
)
from src.repository.database.session import SqlUnitOfWork


def _values(item: Schema) -> dict[str, object]:
    values = item.model_dump()

    for key, value in values.items():
        if isinstance(value, Url):
            values[key] = str(value)
        elif isinstance(value, datetime):
            values[key] = value.astimezone(UTC)

    return values


class SqlAlchemyRepository(CourseRepository):
    def __init__(self, engine: AsyncEngine) -> None:
        self.uow = SqlUnitOfWork(engine)

    @property
    def session(self) -> AsyncSession:
        return self.uow.session

    def transaction(self, *, read_only: bool = False) -> UnitOfWork:
        return self.uow.transaction(read_only=read_only)

    async def get_course(self, course_id: UUID) -> Course | None:
        row = await self.session.get(CourseRow, course_id)
        return Course.model_validate(row) if row else None

    async def list_courses(
        self,
        *,
        course_ids: Set[UUID] | None = None,
        professor_id: UUID | None = None,
        student_id: UUID | None = None,
        status: CourseStatus | None = None,
    ) -> list[Course]:
        query = select(CourseRow)

        if course_ids is not None:
            query = query.where(CourseRow.id.in_(course_ids))
        if professor_id is not None:
            query = query.where(CourseRow.professor_id == professor_id)
        if student_id is not None:
            enrolled = CourseRow.enrollments.any(EnrollmentRow.student_id == student_id)
            query = query.where(enrolled)
        if status is not None:
            query = query.where(CourseRow.status == status)

        rows = await self.session.scalars(query.order_by(CourseRow.id))
        return [Course.model_validate(row) for row in rows]

    async def save_course(self, course: Course) -> None:
        await self.session.merge(CourseRow(**_values(course)))

    async def delete_course(self, course_id: UUID) -> None:
        await self.session.execute(delete(CourseRow).where(CourseRow.id == course_id))

    async def get_assignment(self, assignment_id: UUID) -> Assignment | None:
        row = await self.session.get(AssignmentRow, assignment_id)
        return Assignment.model_validate(row) if row else None

    async def list_assignments(
        self,
        course_id: UUID | None = None,
        *,
        course_ids: Set[UUID] | None = None,
    ) -> list[Assignment]:
        query = select(AssignmentRow)

        if course_id is not None:
            query = query.where(AssignmentRow.course_id == course_id)
        if course_ids is not None:
            query = query.where(AssignmentRow.course_id.in_(course_ids))

        rows = await self.session.scalars(
            query.order_by(AssignmentRow.created_at, AssignmentRow.id)
        )
        return [Assignment.model_validate(row) for row in rows]

    async def save_assignment(self, assignment: Assignment) -> None:
        await self.session.merge(AssignmentRow(**_values(assignment)))

    async def delete_assignment(self, assignment_id: UUID) -> None:
        query = delete(AssignmentRow).where(AssignmentRow.id == assignment_id)
        await self.session.execute(query)

    async def list_student_ids(self, course_id: UUID) -> list[UUID]:
        query = (
            select(EnrollmentRow.student_id)
            .where(EnrollmentRow.course_id == course_id)
            .order_by(EnrollmentRow.student_id)
        )
        return list(await self.session.scalars(query))

    async def is_enrolled(self, course_id: UUID, student_id: UUID) -> bool:
        enrollment = await self.session.get(EnrollmentRow, (course_id, student_id))
        return enrollment is not None

    async def add_enrollment(self, course_id: UUID, student_id: UUID) -> None:
        self.session.add(EnrollmentRow(course_id=course_id, student_id=student_id))
        await self.session.flush()

    async def remove_enrollment(self, course_id: UUID, student_id: UUID) -> None:
        await self.session.execute(
            delete(EnrollmentRow).where(
                EnrollmentRow.course_id == course_id,
                EnrollmentRow.student_id == student_id,
            )
        )

    async def get_submission(self, submission_id: UUID) -> Submission | None:
        row = await self.session.get(SubmissionRow, submission_id)
        return Submission.model_validate(row) if row else None

    async def list_submissions(
        self,
        assignment_id: UUID | None = None,
        student_id: UUID | None = None,
        *,
        course_ids: Set[UUID] | None = None,
    ) -> list[Submission]:
        query = select(SubmissionRow)

        if assignment_id is not None:
            query = query.where(SubmissionRow.assignment_id == assignment_id)
        if student_id is not None:
            query = query.where(SubmissionRow.student_id == student_id)
        if course_ids is not None:
            query = query.join(AssignmentRow).where(
                AssignmentRow.course_id.in_(course_ids),
            )

        rows = await self.session.scalars(
            query.order_by(SubmissionRow.submitted_at, SubmissionRow.id)
        )
        return [Submission.model_validate(row) for row in rows]

    async def save_submission(self, submission: Submission) -> None:
        await self.session.merge(SubmissionRow(**_values(submission)))

    async def get_check(self, check_id: UUID) -> CheckRun | None:
        row = await self.session.get(CheckRow, check_id)
        return CheckRun.model_validate(row) if row else None

    async def list_checks(self, submission_id: UUID | None = None) -> list[CheckRun]:
        query = select(CheckRow)

        if submission_id is not None:
            query = query.where(CheckRow.submission_id == submission_id)

        query = query.order_by(CheckRow.created_at, CheckRow.id)
        rows = await self.session.scalars(query)
        return [CheckRun.model_validate(row) for row in rows]

    async def save_check(self, check: CheckRun) -> None:
        await self.session.merge(CheckRow(**_values(check)))
        await self.session.flush()

    async def get_grade(self, submission_id: UUID) -> Grade | None:
        row = await self.session.scalar(
            select(GradeRow).where(GradeRow.submission_id == submission_id)
        )
        return Grade.model_validate(row) if row else None

    async def save_grade(self, grade: Grade) -> None:
        await self.session.merge(GradeRow(**_values(grade)))

    async def get_idempotency(
        self,
        identity: IdempotencyIdentity,
    ) -> IdempotencyRecord | None:
        row = await self.session.get(IdempotencyRow, identity)
        return IdempotencyRecord(row.payload, row.response) if row else None

    async def save_idempotency(
        self,
        identity: IdempotencyIdentity,
        record: IdempotencyRecord,
    ) -> None:
        actor, operation, key = identity
        if not isinstance(record.response, Schema):
            raise TypeError("Expected a response schema")

        self.session.add(
            IdempotencyRow(
                actor_id=actor,
                operation=operation,
                key=key,
                payload=record.payload,
                response=record.response.model_dump(mode="json"),
            )
        )

    async def enqueue(self, check: CheckRun) -> None:
        self.session.add(
            OutboxRow(
                check_id=check.id,
                payload=check.model_dump(mode="json"),
                created_at=check.created_at,
            )
        )

    async def pending(self) -> list[CheckRun]:
        query = (
            select(OutboxRow.payload)
            .where(OutboxRow.published_at.is_(None))
            .order_by(OutboxRow.created_at, OutboxRow.check_id)
        )

        payloads = await self.session.scalars(query)
        return [CheckRun.model_validate(payload) for payload in payloads]

    async def pending_check(self, check_id: UUID) -> CheckRun | None:
        query = select(OutboxRow.payload).where(
            OutboxRow.check_id == check_id,
            OutboxRow.published_at.is_(None),
        )
        payload = await self.session.scalar(query)
        return CheckRun.model_validate(payload) if payload is not None else None

    async def acknowledge(self, check_id: UUID) -> None:
        await self.session.execute(
            update(OutboxRow)
            .where(OutboxRow.check_id == check_id, OutboxRow.published_at.is_(None))
            .values(published_at=datetime.now(UTC), dispatch_after=None)
        )
