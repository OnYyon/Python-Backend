from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.infrastructure.ports import AssignmentCachePort
from src.models import Actor, Assignment, AssignmentCreate, AssignmentPatch, Page
from src.models.errors import ServiceError
from src.services.access import manages, visibility_denial, visible_ids
from src.services.common import (
    RequestKey,
    Service,
    conflict,
    found,
    page,
    require,
    updated,
)


def validate_dates(item: AssignmentCreate) -> None:
    if item.starts_at >= item.ends_at:
        raise ServiceError(400, "INVALID_DATES", "Start must precede end")


@dataclass
class AssignmentsService(Service):
    cache: AssignmentCachePort | None = None

    async def list_assignments(
        self,
        actor: Actor,
        course_id: UUID | None,
        offset: int,
        limit: int,
    ) -> Page[Assignment]:
        async with self.repo.transaction(read_only=True):
            allowed = await visible_ids(self.repo, actor)
            items = await self.repo.list_assignments(course_id, course_ids=allowed)

            return page(items, offset, limit)

    async def get_assignment(self, actor: Actor, assignment_id: UUID) -> Assignment:
        item, token = None, None
        if self.cache is not None:
            item, token = await self.cache.lookup(assignment_id)

        async with self.repo.transaction(read_only=True):
            if item is None:
                item = found(await self.repo.get_assignment(assignment_id))

            course = await self.course(item.course_id)
            if reason := await visibility_denial(self.repo, actor, course):
                raise ServiceError(404, "NOT_FOUND", "Assignment not found", log_reason=reason)

        if self.cache is not None and token is not None:
            await self.cache.store(item, token)

        return item

    async def create_assignment(
        self,
        actor: Actor,
        data: AssignmentCreate,
        key: UUID,
    ) -> Assignment:
        request = RequestKey(
            actor,
            "assignment",
            key,
            data.model_dump_json(),
            Assignment,
        )

        async with self.repo.transaction():
            require(manages(actor, await self.course(data.course_id)))

            if previous := await request.replay(self.repo):
                return previous

            validate_dates(data)
            now = datetime.now(UTC)
            item = Assignment(
                **data.model_dump(),
                id=uuid4(),
                created_at=now,
                updated_at=now,
            )

            await self.repo.save_assignment(item)
            return await request.save(self.repo, item)

    async def editable(self, actor: Actor, assignment_id: UUID) -> Assignment:
        item = found(await self.repo.get_assignment(assignment_id))
        require(manages(actor, await self.course(item.course_id)))
        conflict(
            datetime.now(UTC) >= item.starts_at,
            "ASSIGNMENT_STARTED",
            "Assignment has started",
        )

        return item

    async def update_assignment(
        self,
        actor: Actor,
        assignment_id: UUID,
        data: AssignmentPatch,
    ) -> Assignment:
        async with self.repo.transaction():
            item = updated(await self.editable(actor, assignment_id), data)
            validate_dates(item)

            await self.repo.save_assignment(item)

        if self.cache is not None:
            await self.cache.invalidate(assignment_id)

        return item

    async def delete_assignment(self, actor: Actor, assignment_id: UUID) -> None:
        async with self.repo.transaction():
            await self.editable(actor, assignment_id)
            await self.repo.delete_assignment(assignment_id)

        if self.cache is not None:
            await self.cache.invalidate(assignment_id)
