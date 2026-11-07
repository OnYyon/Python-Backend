from abc import ABC, abstractmethod
from uuid import UUID

from src.models import Actor, Page, Student


class EnrollmentsService(ABC):
    """Business service contract; implementation will be added separately."""

    @abstractmethod
    async def students(
        self, actor: Actor, course_id: UUID, offset: int, limit: int
    ) -> Page[Student]: ...

    @abstractmethod
    async def enroll(self, actor: Actor, course_id: UUID, student_id: UUID) -> None: ...

    @abstractmethod
    async def unenroll(self, actor: Actor, course_id: UUID, student_id: UUID) -> None: ...
