from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from pydantic import ValidationError

from src.models import Actor, Course, CourseStatus, Page, Pagination, Role, Submission
from src.models.common import Schema
from src.models.errors import ServiceError
from src.repository.contract import CourseRepository, IdempotencyRecord


def require(condition: bool) -> None:
    if not condition:
        raise ServiceError(403, "FORBIDDEN", "Access denied")


def found[T](value: T | None) -> T:
    if value is None:
        raise ServiceError(404, "NOT_FOUND", "Resource not found")
    return value


def conflict(condition: bool, code: str, detail: str) -> None:
    if condition:
        raise ServiceError(409, code, detail)


def manages(actor: Actor, course: Course) -> bool:
    return actor.role == Role.ADMIN or (
        actor.role == Role.PROFESSOR and actor.id == course.professor_id
    )


def visible(actor: Actor, course: Course) -> bool:
    return manages(actor, course) or (
        actor.role == Role.STUDENT and course.status == CourseStatus.PUBLISHED
    )


def page[T](items: list[T], offset: int, limit: int) -> Page[T]:
    return Page(
        data=items[offset : offset + limit],
        pagination=Pagination(offset=offset, limit=limit, total=len(items)),
    )


def updated[T: Schema](item: T, changes: Schema) -> T:
    fields = changes.model_dump(exclude_unset=True)
    if not fields:
        raise ServiceError(400, "EMPTY_PATCH", "Specify at least one field")
    try:
        return type(item).model_validate(
            {**item.model_dump(), **fields, "updated_at": datetime.now(UTC)}
        )
    except ValidationError as exc:
        raise ServiceError(400, "INVALID_UPDATE", "Invalid field value") from exc


@dataclass
class RequestKey[T: Schema]:
    actor: Actor
    operation: str
    key: UUID
    payload: str
    model: type[T]

    async def replay(self, repo: CourseRepository) -> T | None:
        record = await repo.get_idempotency((self.actor.id, self.operation, self.key))
        if record is None:
            return None
        conflict(
            record.payload != self.payload, "KEY_REUSED", "Key already used with another payload"
        )
        return self.model.model_validate(record.response)

    async def save(self, repo: CourseRepository, result: T) -> T:
        await repo.save_idempotency(
            (self.actor.id, self.operation, self.key), IdempotencyRecord(self.payload, result)
        )
        return result


@dataclass
class Service:
    repo: CourseRepository

    async def course(self, course_id: UUID) -> Course:
        return found(await self.repo.get_course(course_id))

    async def submission(
        self, actor: Actor, submission_id: UUID, *, write: bool = False
    ) -> Submission:
        item = found(await self.repo.get_submission(submission_id))
        if actor.role == Role.STUDENT:
            require(not write and actor.id == item.student_id)
        else:
            assignment = found(await self.repo.get_assignment(item.assignment_id))
            require(manages(actor, await self.course(assignment.course_id)))
        return item
