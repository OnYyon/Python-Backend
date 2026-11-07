from abc import ABC, abstractmethod
from uuid import UUID

from src.models import Actor, Grade, GradeWrite


class GradesService(ABC):
    """Business service contract; implementation will be added separately."""

    @abstractmethod
    async def get_grade(self, actor: Actor, submission_id: UUID) -> Grade: ...

    @abstractmethod
    async def write_grade(self, actor: Actor, submission_id: UUID, data: GradeWrite) -> Grade: ...
