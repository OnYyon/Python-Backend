"""One isolated store per application. All persistence calls require a unit of work."""

import asyncio
from collections.abc import Set
from copy import deepcopy
from dataclasses import dataclass, field
from types import TracebackType
from uuid import UUID

from src.models import Assignment, CheckRun, Course, CourseStatus, Grade, Submission
from src.repository.contract import (
    CourseRepository,
    IdempotencyIdentity,
    IdempotencyRecord,
)


@dataclass
class State:
    courses: dict[UUID, Course] = field(default_factory=dict)
    assignments: dict[UUID, Assignment] = field(default_factory=dict)
    enrollments: dict[UUID, list[UUID]] = field(default_factory=dict)
    submissions: dict[UUID, Submission] = field(default_factory=dict)
    checks: dict[UUID, CheckRun] = field(default_factory=dict)
    grades: dict[UUID, Grade] = field(default_factory=dict)
    responses: dict[IdempotencyIdentity, IdempotencyRecord] = field(
        default_factory=dict,
    )
    outbox: dict[UUID, CheckRun] = field(default_factory=dict)


class MemoryUnitOfWork:
    def __init__(self, repo: MemoryRepository) -> None:
        self.repo = repo

    async def __aenter__(self) -> None:
        repo = self.repo
        if repo.owner is asyncio.current_task():
            raise RuntimeError("Nested transactions are unsupported")

        await repo.lock.acquire()
        try:
            self.snapshot = deepcopy(repo.state)
            repo.owner = asyncio.current_task()
        except BaseException:
            repo.lock.release()
            raise

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            self.repo.state = self.snapshot

        self.repo.owner = None
        self.repo.lock.release()


class MemoryRepository(CourseRepository):
    def __init__(self) -> None:
        self.state = State()
        self.owner: asyncio.Task | None = None
        self.lock = asyncio.Lock()

    @property
    def data(self) -> State:
        if self.owner is not asyncio.current_task():
            raise RuntimeError("Persistence requires a transaction")

        return self.state

    def transaction(self, *, read_only: bool = False) -> MemoryUnitOfWork:
        del read_only
        return MemoryUnitOfWork(self)

    async def list_courses(
        self,
        *,
        course_ids: Set[UUID] | None = None,
        professor_id: UUID | None = None,
        student_id: UUID | None = None,
        status: CourseStatus | None = None,
    ) -> list[Course]:
        return deepcopy(
            [
                c
                for c in self.data.courses.values()
                if (course_ids is None or c.id in course_ids)
                and (professor_id is None or c.professor_id == professor_id)
                and (student_id is None or student_id in self.data.enrollments.get(c.id, []))
                and (status is None or c.status == status)
            ]
        )

    async def delete_course(self, course_id: UUID) -> None:
        del self.data.courses[course_id]
        self.data.enrollments.pop(course_id, None)

    async def list_assignments(
        self,
        course_id: UUID | None = None,
        *,
        course_ids: Set[UUID] | None = None,
    ) -> list[Assignment]:
        return deepcopy(
            [
                a
                for a in self.data.assignments.values()
                if (course_id is None or a.course_id == course_id)
                and (course_ids is None or a.course_id in course_ids)
            ]
        )

    async def delete_assignment(self, assignment_id: UUID) -> None:
        del self.data.assignments[assignment_id]

    async def list_student_ids(self, course_id: UUID) -> list[UUID]:
        return self.data.enrollments.get(course_id, []).copy()

    async def is_enrolled(self, course_id: UUID, student_id: UUID) -> bool:
        return student_id in self.data.enrollments.get(course_id, [])

    async def add_enrollment(self, course_id: UUID, student_id: UUID) -> None:
        self.data.enrollments.setdefault(course_id, []).append(student_id)

    async def remove_enrollment(self, course_id: UUID, student_id: UUID) -> None:
        self.data.enrollments[course_id].remove(student_id)

    async def list_submissions(
        self,
        assignment_id: UUID | None = None,
        student_id: UUID | None = None,
        *,
        course_ids: Set[UUID] | None = None,
    ) -> list[Submission]:
        return deepcopy(
            [
                s
                for s in self.data.submissions.values()
                if (assignment_id is None or s.assignment_id == assignment_id)
                and (student_id is None or s.student_id == student_id)
                and (
                    course_ids is None
                    or self.data.assignments[s.assignment_id].course_id in course_ids
                )
            ]
        )

    async def list_checks(self, submission_id: UUID | None = None) -> list[CheckRun]:
        return deepcopy(
            [
                c
                for c in self.data.checks.values()
                if submission_id is None or c.submission_id == submission_id
            ]
        )

    async def get_idempotency(
        self,
        identity: IdempotencyIdentity,
    ) -> IdempotencyRecord | None:
        return deepcopy(self.data.responses.get(identity))

    async def save_idempotency(
        self,
        identity: IdempotencyIdentity,
        record: IdempotencyRecord,
    ) -> None:
        self.data.responses[identity] = deepcopy(record)

    async def enqueue(self, check: CheckRun) -> None:
        self.data.outbox[check.id] = deepcopy(check)

    async def pending(self) -> list[CheckRun]:
        return deepcopy(list(self.data.outbox.values()))

    async def pending_check(self, check_id: UUID) -> CheckRun | None:
        return deepcopy(self.data.outbox.get(check_id))

    async def acknowledge(self, check_id: UUID) -> None:
        self.data.outbox.pop(check_id, None)

    async def get_course(self, course_id: UUID) -> Course | None:
        return deepcopy(self.data.courses.get(course_id))

    async def save_course(self, course: Course) -> None:
        self.data.courses[course.id] = deepcopy(course)

    async def get_assignment(self, assignment_id: UUID) -> Assignment | None:
        return deepcopy(self.data.assignments.get(assignment_id))

    async def save_assignment(self, assignment: Assignment) -> None:
        self.data.assignments[assignment.id] = deepcopy(assignment)

    async def get_submission(self, submission_id: UUID) -> Submission | None:
        return deepcopy(self.data.submissions.get(submission_id))

    async def save_submission(self, submission: Submission) -> None:
        self.data.submissions[submission.id] = deepcopy(submission)

    async def get_check(self, check_id: UUID) -> CheckRun | None:
        return deepcopy(self.data.checks.get(check_id))

    async def save_check(self, check: CheckRun) -> None:
        self.data.checks[check.id] = deepcopy(check)

    async def get_grade(self, submission_id: UUID) -> Grade | None:
        return deepcopy(self.data.grades.get(submission_id))

    async def save_grade(self, grade: Grade) -> None:
        self.data.grades[grade.submission_id] = deepcopy(grade)
