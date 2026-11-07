from abc import ABC, abstractmethod
from uuid import UUID

from src.models import Actor, Course, CourseCreate, CoursePatch, CourseStatus, CourseUpdate, Page


class CoursesService(ABC):
    """Business service contract; implementation will be added separately."""

    @abstractmethod
    async def list_courses(
        self,
        actor: Actor,
        offset: int,
        limit: int,
        sort: str,
        status: CourseStatus | None,
        professor_id: UUID | None,
    ) -> Page[Course]: ...

    @abstractmethod
    async def get_course(self, actor: Actor, course_id: UUID) -> Course: ...

    @abstractmethod
    async def create_course(self, actor: Actor, data: CourseCreate, key: UUID) -> Course: ...

    @abstractmethod
    async def update_course(
        self, actor: Actor, course_id: UUID, data: CoursePatch | CourseUpdate
    ) -> Course: ...

    @abstractmethod
    async def delete_course(self, actor: Actor, course_id: UUID) -> None: ...
