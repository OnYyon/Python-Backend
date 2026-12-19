from uuid import UUID

from src.models import Actor, Page, Role, Student
from src.models.errors import ServiceError
from src.services.access import manages
from src.services.common import Service, conflict, page, require


class EnrollmentsService(Service):
    async def students(
        self,
        actor: Actor,
        course_id: UUID,
        offset: int,
        limit: int,
    ) -> Page[Student]:
        async with self.repo.transaction(read_only=True):
            require(manages(actor, await self.course(course_id)))
            ids = page(await self.repo.list_student_ids(course_id), offset, limit)
            return Page(
                data=[Student(id=uid) for uid in ids.data],
                pagination=ids.pagination,
            )

    async def enroll(
        self,
        actor: Actor,
        course_id: UUID,
        student_id: UUID,
    ) -> None:
        require(actor.role == Role.ADMIN, "admin_required")
        require(course_id in actor.course_ids, "course_grant_missing")

        async with self.repo.transaction():
            await self.course(course_id)
            conflict(
                await self.repo.is_enrolled(course_id, student_id),
                "ALREADY_ENROLLED",
                "Student already enrolled",
            )

            await self.repo.add_enrollment(course_id, student_id)

    async def unenroll(
        self,
        actor: Actor,
        course_id: UUID,
        student_id: UUID,
    ) -> None:
        require(actor.role == Role.ADMIN, "admin_required")
        require(course_id in actor.course_ids, "course_grant_missing")

        async with self.repo.transaction():
            await self.course(course_id)

            if not await self.repo.is_enrolled(course_id, student_id):
                raise ServiceError(404, "NOT_ENROLLED", "Student not enrolled")

            await self.repo.remove_enrollment(course_id, student_id)
