from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.models import (
    Actor,
    CheckResult,
    CheckRun,
    CheckStatus,
    CheckType,
    SubmissionStatus,
)
from src.services.common import RequestKey, Service, conflict, found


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

    async def complete(self, event: CheckResult) -> None:
        async with self.repo.transaction():
            run = found(await self.repo.get_check(event.check_id))
            status = CheckStatus.PASSED if event.passed else CheckStatus.FAILED

            if run.status in {CheckStatus.PASSED, CheckStatus.FAILED}:
                recorded = (run.status, run.score, run.result)
                conflict(
                    recorded != (status, event.score, event.result),
                    "CHECK_COMPLETED",
                    "A different result was already recorded",
                )
                return

            run.status = status
            run.score = event.score
            run.result = event.result
            run.completed_at = datetime.now(UTC)
            await self.repo.save_check(run)
            await self.repo.acknowledge(run.id)

            submission = found(await self.repo.get_submission(run.submission_id))
            checks = await self.repo.list_checks(submission.id)
            submission.status = submission_status(checks)
            await self.repo.save_submission(submission)


def submission_status(checks: list[CheckRun]) -> SubmissionStatus:
    if any(run.status in {CheckStatus.QUEUED, CheckStatus.RUNNING} for run in checks):
        return SubmissionStatus.CHECKING

    ordered = sorted(checks, key=lambda run: (run.created_at, run.id))
    latest = {run.type: run.status for run in ordered}

    if CheckStatus.FAILED in latest.values():
        return SubmissionStatus.FAILED

    return SubmissionStatus.CHECKED
