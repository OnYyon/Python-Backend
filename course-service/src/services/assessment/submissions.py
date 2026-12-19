from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.models import Actor, Page, Role, Submission, SubmissionCreate, SubmissionStatus
from src.models.errors import ServiceError
from src.services.access import visibility_denial, visible_ids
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
            require(student_id is None or student_id == actor.id, "own_submissions_only")
            student_id = actor.id

        async with self.repo.transaction(read_only=True):
            courses = await visible_ids(self.repo, actor)
            items = await self.repo.list_submissions(
                assignment_id,
                student_id,
                course_ids=courses,
            )

            if status is not None:
                items = [s for s in items if s.status == status]

            return page(items, offset, limit)

    async def create_submission(
        self,
        actor: Actor,
        data: SubmissionCreate,
        key: UUID,
    ) -> Submission:
        require(actor.role == Role.STUDENT, "student_required")
        request = RequestKey(
            actor,
            "submission",
            key,
            data.model_dump_json(),
            Submission,
        )

        async with self.repo.transaction():
            task = found(await self.repo.get_assignment(data.assignment_id))
            course = await self.course(task.course_id)
            if reason := await visibility_denial(self.repo, actor, course):
                raise ServiceError(403, "FORBIDDEN", "Access denied", log_reason=reason)

            if previous := await request.replay(self.repo):
                return previous

            now = datetime.now(UTC)
            conflict(
                not task.starts_at <= now < task.ends_at,
                "CLOSED",
                "Outside submission window",
                reason="not_started" if now < task.starts_at else "deadline_passed",
            )

            attempts = await self.repo.list_submissions(task.id, actor.id)
            conflict(
                len(attempts) >= task.attempts_limit,
                "ATTEMPTS_EXHAUSTED",
                "No attempts left",
                reason=f"attempts_used_{len(attempts)}_of_{task.attempts_limit}",
            )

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
        async with self.repo.transaction(read_only=True):
            return await self.submission(actor, submission_id)
