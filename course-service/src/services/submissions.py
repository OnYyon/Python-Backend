from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.models import Actor, Page, Role, Submission, SubmissionCreate, SubmissionStatus
from src.services.access import visible, visible_ids
from src.services.common import (
    RequestKey,
    Service,
    conflict,
    found,
    page,
    require,
)


class SubmissionsService(Service):
    async def list_submissions(
        self,
        actor: Actor,
        assignment_id: UUID | None,
        student_id: UUID | None,
        status: SubmissionStatus | None,
        offset: int,
        limit: int,
    ) -> Page[Submission]:
        if actor.role == Role.STUDENT:
            require(student_id is None or student_id == actor.id)
            student_id = actor.id
        async with self.repo.transaction():
            items = await self.repo.list_submissions(assignment_id, student_id)
            courses = await visible_ids(self.repo, actor)
            allowed = {a.id for a in await self.repo.list_assignments() if a.course_id in courses}
            items = [s for s in items if s.assignment_id in allowed]
            if status is not None:
                items = [s for s in items if s.status == status]
            return page(items, offset, limit)

    async def create_submission(
        self, actor: Actor, data: SubmissionCreate, key: UUID
    ) -> Submission:
        require(actor.role == Role.STUDENT)
        request = RequestKey(actor, "submission", key, data.model_dump_json(), Submission)
        async with self.repo.transaction():
            task = found(await self.repo.get_assignment(data.assignment_id))
            require(await visible(self.repo, actor, await self.course(task.course_id)))
            if previous := await request.replay(self.repo):
                return previous
            now = datetime.now(UTC)
            conflict(
                not task.starts_at <= now < task.ends_at, "CLOSED", "Outside submission window"
            )
            attempts = await self.repo.list_submissions(task.id, actor.id)
            conflict(len(attempts) >= task.attempts_limit, "ATTEMPTS_EXHAUSTED", "No attempts left")
            item = Submission(
                **data.model_dump(),
                id=uuid4(),
                student_id=actor.id,
                status=SubmissionStatus.SUBMITTED,
                submitted_at=now,
            )
            await self.repo.save_submission(item)
            return await request.save(self.repo, item)

    async def get_submission(self, actor: Actor, submission_id: UUID) -> Submission:
        async with self.repo.transaction():
            return await self.submission(actor, submission_id)
