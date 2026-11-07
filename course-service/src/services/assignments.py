from abc import ABC, abstractmethod
from uuid import UUID

from src.models import Actor, Assignment, AssignmentCreate, AssignmentPatch, Page


class AssignmentsService(ABC):
    """Business service contract; implementation will be added separately."""

    @abstractmethod
    async def list_assignments(
        self, actor: Actor, course_id: UUID | None, offset: int, limit: int
    ) -> Page[Assignment]: ...

    @abstractmethod
    async def get_assignment(self, actor: Actor, assignment_id: UUID) -> Assignment: ...

    @abstractmethod
    async def create_assignment(
        self, actor: Actor, data: AssignmentCreate, key: UUID
    ) -> Assignment: ...

    @abstractmethod
    async def update_assignment(
        self, actor: Actor, assignment_id: UUID, data: AssignmentPatch
    ) -> Assignment: ...

    @abstractmethod
    async def delete_assignment(self, actor: Actor, assignment_id: UUID) -> None: ...
