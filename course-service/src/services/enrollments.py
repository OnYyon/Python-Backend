from dataclasses import dataclass
from uuid import UUID

from src.infrastructure.ports import StudentDirectory
from src.models import Actor, Page, Role, Student
from src.models.errors import ServiceError
from src.services.common import Service, conflict, manages, page, require


@dataclass
class EnrollmentsService(Service):
    directory: StudentDirectory

    async def students(
        self, actor: Actor, course_id: UUID, offset: int, limit: int
    ) -> Page[Student]:
        async with self.repo.transaction():
            require(manages(actor, await self.course(course_id)))
            ids = page(await self.repo.list_student_ids(course_id), offset, limit)
        return Page(
            data=[await self.directory.get_student(i) for i in ids.data], pagination=ids.pagination
        )

    async def enroll(self, actor: Actor, course_id: UUID, student_id: UUID) -> None:
        require(actor.role == Role.ADMIN)
        async with self.repo.transaction():
            await self.course(course_id)
            conflict(
                await self.repo.is_enrolled(course_id, student_id),
                "ALREADY_ENROLLED",
                "Student already enrolled",
            )
            await self.repo.add_enrollment(course_id, student_id)

    async def unenroll(self, actor: Actor, course_id: UUID, student_id: UUID) -> None:
        require(actor.role == Role.ADMIN)
        async with self.repo.transaction():
            await self.course(course_id)
            if not await self.repo.is_enrolled(course_id, student_id):
                raise ServiceError(404, "NOT_ENROLLED", "Student not enrolled")
            await self.repo.remove_enrollment(course_id, student_id)
