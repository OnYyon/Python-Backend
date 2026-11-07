from abc import ABC, abstractmethod
from uuid import UUID

from src.models import Actor, CheckRun, CheckType


class ChecksService(ABC):
    """Business service contract; implementation will be added separately."""

    @abstractmethod
    async def checks(self, actor: Actor, submission_id: UUID) -> list[CheckRun]: ...

    @abstractmethod
    async def start_check(
        self, actor: Actor, submission_id: UUID, kind: CheckType, key: UUID
    ) -> tuple[CheckRun, bool]: ...
