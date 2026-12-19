from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.models import Actor, Grade, GradeWrite
from src.services.common import Service, found


class GradesService(Service):
    async def get_grade(self, actor: Actor, submission_id: UUID) -> Grade:
        async with self.repo.transaction(read_only=True):
            await self.submission(actor, submission_id)
            return found(await self.repo.get_grade(submission_id))

    async def write_grade(
        self,
        actor: Actor,
        submission_id: UUID,
        data: GradeWrite,
    ) -> Grade:
        async with self.repo.transaction():
            await self.submission(actor, submission_id, write=True)
            old = await self.repo.get_grade(submission_id)

            now = datetime.now(UTC)
            item = Grade(
                **data.model_dump(),
                id=old.id if old else uuid4(),
                submission_id=submission_id,
                graded_by=actor.id,
                created_at=old.created_at if old else now,
                updated_at=now,
            )

            await self.repo.save_grade(item)

            return item
