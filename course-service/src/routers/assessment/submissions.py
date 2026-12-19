from uuid import UUID

from fastapi import APIRouter

from src.models import Page, Submission, SubmissionCreate, SubmissionStatus
from src.routers.dependencies import CurrentActor, IdempotencyKey, Limit, Offset
from src.routers.dependencies import SubmissionsDependency as Service

router = APIRouter(prefix="/api/v1")


@router.get("/submissions", tags=["Submissions"], response_model=Page[Submission])
async def submissions(
    service: Service,
    actor: CurrentActor,
    assignment_id: UUID | None = None,
    student_id: UUID | None = None,
    status: SubmissionStatus | None = None,
    offset: Offset = 0,
    limit: Limit = 10,
) -> Page[Submission]:
    return await service.list_submissions(
        actor,
        assignment_id,
        student_id,
        status,
        offset,
        limit,
    )


@router.post(
    "/submissions",
    tags=["Submissions"],
    response_model=Submission,
    status_code=201,
)
async def create_submission(
    service: Service,
    actor: CurrentActor,
    data: SubmissionCreate,
    key: IdempotencyKey,
) -> Submission:
    return await service.create_submission(actor, data, key)


@router.get(
    "/submissions/{submission_id}",
    tags=["Submissions"],
    response_model=Submission,
)
async def submission(
    submission_id: UUID,
    service: Service,
    actor: CurrentActor,
) -> Submission:
    return await service.get_submission(actor, submission_id)
