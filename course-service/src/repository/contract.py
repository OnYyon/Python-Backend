"""Single storage boundary for Course Service, independent of a database driver."""

from abc import ABC, abstractmethod
from collections.abc import Set
from dataclasses import dataclass
from types import TracebackType
from typing import Protocol
from uuid import UUID

from src.models import Assignment, CheckRun, Course, CourseStatus, Grade, Submission

type IdempotencyIdentity = tuple[UUID, str, UUID]


@dataclass(frozen=True)
class IdempotencyRecord:
    payload: str
    response: object


class UnitOfWork(Protocol):
    async def __aenter__(self) -> None: ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
        /,
    ) -> bool | None: ...


class CourseRepository(ABC):
    """Persistence operations only; authorization and business rules live in services.

    Reads return detached values. Use transaction() around related reads/writes
    to make constraints and idempotency atomic. The adapter must serialize these
    transactions and roll back their changes if the block fails or is cancelled.
    Async methods allow an SQL adapter without blocking the application's loop.
    """

    @abstractmethod
    def transaction(self, *, read_only: bool = False) -> UnitOfWork: ...

    @abstractmethod
    async def get_course(self, course_id: UUID) -> Course | None: ...

    @abstractmethod
    async def list_courses(
        self,
        *,
        course_ids: Set[UUID] | None = None,
        professor_id: UUID | None = None,
        student_id: UUID | None = None,
        status: CourseStatus | None = None,
    ) -> list[Course]: ...

    @abstractmethod
    async def save_course(self, course: Course) -> None: ...

    @abstractmethod
    async def delete_course(self, course_id: UUID) -> None: ...

    @abstractmethod
    async def get_assignment(self, assignment_id: UUID) -> Assignment | None: ...

    @abstractmethod
    async def list_assignments(
        self,
        course_id: UUID | None = None,
        *,
        course_ids: Set[UUID] | None = None,
    ) -> list[Assignment]: ...

    @abstractmethod
    async def save_assignment(self, assignment: Assignment) -> None: ...

    @abstractmethod
    async def delete_assignment(self, assignment_id: UUID) -> None: ...

    @abstractmethod
    async def list_student_ids(self, course_id: UUID) -> list[UUID]: ...

    @abstractmethod
    async def is_enrolled(self, course_id: UUID, student_id: UUID) -> bool: ...

    @abstractmethod
    async def add_enrollment(self, course_id: UUID, student_id: UUID) -> None: ...

    @abstractmethod
    async def remove_enrollment(self, course_id: UUID, student_id: UUID) -> None: ...

    @abstractmethod
    async def get_submission(self, submission_id: UUID) -> Submission | None: ...

    @abstractmethod
    async def list_submissions(
        self,
        assignment_id: UUID | None = None,
        student_id: UUID | None = None,
        *,
        course_ids: Set[UUID] | None = None,
    ) -> list[Submission]: ...

    @abstractmethod
    async def save_submission(self, submission: Submission) -> None: ...

    @abstractmethod
    async def get_check(self, check_id: UUID) -> CheckRun | None: ...

    @abstractmethod
    async def list_checks(
        self,
        submission_id: UUID | None = None,
    ) -> list[CheckRun]: ...

    @abstractmethod
    async def save_check(self, check: CheckRun) -> None: ...

    @abstractmethod
    async def get_grade(self, submission_id: UUID) -> Grade | None: ...

    @abstractmethod
    async def save_grade(self, grade: Grade) -> None: ...

    @abstractmethod
    async def get_idempotency(
        self,
        identity: IdempotencyIdentity,
    ) -> IdempotencyRecord | None: ...

    @abstractmethod
    async def save_idempotency(
        self,
        identity: IdempotencyIdentity,
        record: IdempotencyRecord,
    ) -> None: ...

    @abstractmethod
    async def enqueue(self, check: CheckRun) -> None: ...

    @abstractmethod
    async def pending(self) -> list[CheckRun]: ...

    @abstractmethod
    async def pending_check(self, check_id: UUID) -> CheckRun | None: ...

    @abstractmethod
    async def acknowledge(self, check_id: UUID) -> None: ...
