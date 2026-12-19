from uuid import UUID

from fastapi import APIRouter

from src.models import CheckRun
from src.routers.dependencies import ChecksDependency as Service
from src.routers.dependencies import CurrentActor, IdempotencyKey

router = APIRouter(prefix="/api/v1")


@router.get(
    "/submissions/{submission_id}/checks",
    tags=["Submissions"],
    response_model=list[CheckRun],
    response_model_exclude_none=True,
)
async def checks(
    submission_id: UUID,
    service: Service,
    actor: CurrentActor,
) -> list[CheckRun]:
    raise NotImplementedError("Course Service is a scaffold")


@router.post(
    "/submissions/{submission_id}/checks/code",
    tags=["Submissions"],
    response_model=CheckRun,
    response_model_exclude_none=True,
    status_code=202,
)
async def code_check(
    submission_id: UUID,
    service: Service,
    actor: CurrentActor, 
    key: IdempotencyKey,
) -> CheckRun:
    raise NotImplementedError("Course Service is a scaffold")


@router.post(
    "/submissions/{submission_id}/checks/similarity",
    tags=["Submissions"],
    response_model=CheckRun,
    response_model_exclude_none=True,
    status_code=202,
)
async def similarity_check(
    submission_id: UUID,
    service: Service,
    actor: CurrentActor,
    key: IdempotencyKey,
) -> CheckRun:
    raise NotImplementedError("Course Service is a scaffold")
