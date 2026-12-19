from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.models import Actor, CheckRun, CheckStatus, CheckType, SubmissionStatus
from src.services.common import RequestKey, Service


class ChecksService(Service):
    async def checks(self, actor: Actor, submission_id: UUID) -> list[CheckRun]:
        async with self.repo.transaction(read_only=True):
            await self.submission(actor, submission_id)
            return await self.repo.list_checks(submission_id)

    async def start_check(
        self,
        actor: Actor,
        submission_id: UUID,
        kind: CheckType,
        key: UUID,
    ) -> tuple[CheckRun, bool]:
        request = RequestKey(actor, f"check:{kind}", key, str(submission_id), CheckRun)

        async with self.repo.transaction():
            submission = await self.submission(actor, submission_id, write=True)

            if previous := await request.replay(self.repo):
                return previous, False

            run = CheckRun(
                id=uuid4(),
                submission_id=submission_id,
                type=kind,
                status=CheckStatus.QUEUED,
                created_at=datetime.now(UTC),
            )

            submission.status = SubmissionStatus.CHECKING
            await self.repo.save_submission(submission)
            await self.repo.save_check(run)
            await self.repo.enqueue(run)
            await request.save(self.repo, run)

            return run, True
