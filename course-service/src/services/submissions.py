from abc import ABC, abstractmethod
from uuid import UUID

from src.models import (
    Actor,
    Page,
    Submission,
    SubmissionCreate,
    SubmissionStatus,
)


class SubmissionsService(ABC):
    """Business service contract; implementation will be added separately."""

    @abstractmethod
    async def list_submissions(
        self,
        actor: Actor,
        assignment_id: UUID | None,
        student_id: UUID | None,
        status: SubmissionStatus | None,
        offset: int,
        limit: int,
    ) -> Page[Submission]: ...

    @abstractmethod
    async def create_submission(
        self, actor: Actor, data: SubmissionCreate, key: UUID
    ) -> Submission: ...

    @abstractmethod
    async def get_submission(self, actor: Actor, submission_id: UUID) -> Submission: ...
