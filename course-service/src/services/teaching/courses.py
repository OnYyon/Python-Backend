from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.models import (
    Actor,
    Course,
    CourseCreate,
    CoursePatch,
    CourseStatus,
    CourseUpdate,
    Page,
    Role,
)
from src.models.errors import ServiceError
from src.services.access import manages, visibility_denial, visible_courses
from src.services.common import (
    RequestKey,
    Service,
    conflict,
    page,
    require,
    updated,
)


class CoursesService(Service):
    async def list_courses(
        self,
        actor: Actor,
        offset: int,
        limit: int,
        sort: str,
        status: CourseStatus | None,
        professor_id: UUID | None,
    ) -> Page[Course]:
        field, _, direction = sort.partition(":")
        if field not in Course.model_fields or direction not in ("asc", "desc"):
            raise ServiceError(400, "INVALID_SORT", "Invalid sort field or order")

        async with self.repo.transaction(read_only=True):
            items = [
                c
                for c in await visible_courses(self.repo, actor)
                if (status is None or c.status == status)
                and (professor_id is None or c.professor_id == professor_id)
            ]

        items.sort(key=lambda c: getattr(c, field), reverse=direction == "desc")

        return page(items, offset, limit)

    async def get_course(self, actor: Actor, course_id: UUID) -> Course:
        async with self.repo.transaction(read_only=True):
            item = await self.course(course_id)

            if reason := await visibility_denial(self.repo, actor, item):
                raise ServiceError(404, "NOT_FOUND", "Course not found", log_reason=reason)

            return item

    async def create_course(
        self,
        actor: Actor,
        data: CourseCreate,
        key: UUID,
    ) -> Course:
        require(actor.role == Role.ADMIN, "admin_required")
        request = RequestKey(actor, "course", key, data.model_dump_json(), Course)

        async with self.repo.transaction():
            if previous := await request.replay(self.repo):
                return previous

            now = datetime.now(UTC)
            item = Course(
                **data.model_dump(),
                id=uuid4(),
                status=CourseStatus.DRAFT,
                created_at=now,
                updated_at=now,
            )

            await self.repo.save_course(item)
            return await request.save(self.repo, item)

    async def update_course(
        self,
        actor: Actor,
        course_id: UUID,
        data: CoursePatch | CourseUpdate,
    ) -> Course:
        async with self.repo.transaction():
            item = await self.course(course_id)
            require(manages(actor, item))

            if actor.role != Role.ADMIN:
                require(
                    isinstance(data, CoursePatch)
                    and data.model_fields_set <= {"title", "description"},
                    "professor_can_patch_title_description_only",
                )

            result = updated(item, data)

            await self.repo.save_course(result)

            return result

    async def delete_course(self, actor: Actor, course_id: UUID) -> None:
        require(actor.role == Role.ADMIN, "admin_required")
        require(course_id in actor.course_ids, "course_grant_missing")

        async with self.repo.transaction():
            await self.course(course_id)
            conflict(
                bool(
                    await self.repo.list_student_ids(course_id)
                    or await self.repo.list_assignments(course_id)
                ),
                "COURSE_IN_USE",
                "Remove assignments and enrollments first",
            )

            await self.repo.delete_course(course_id)
