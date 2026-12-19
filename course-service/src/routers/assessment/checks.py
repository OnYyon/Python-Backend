from uuid import UUID

from fastapi import APIRouter, Request

from src.models import CheckRun, CheckType
from src.routers.dependencies import CheckActor, CurrentActor, IdempotencyKey
from src.routers.dependencies import ChecksDependency as Service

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
    return await service.checks(actor, submission_id)


@router.post(
    "/submissions/{submission_id}/checks/code",
    tags=["Submissions"],
    response_model=CheckRun,
    response_model_exclude_none=True,
    status_code=202,
)
async def code_check(
    request: Request,
    submission_id: UUID,
    service: Service,
    actor: CheckActor,
    key: IdempotencyKey,
) -> CheckRun:
    run, created = await service.start_check(actor, submission_id, CheckType.CODE, key)
    request.state.stage = "outbox"
    request.state.check_id = run.id
    request.state.outcome = "queued" if created else "replayed"
    return run


@router.post(
    "/submissions/{submission_id}/checks/similarity",
    tags=["Submissions"],
    response_model=CheckRun,
    response_model_exclude_none=True,
    status_code=202,
)
async def similarity_check(
    request: Request,
    submission_id: UUID,
    service: Service,
    actor: CheckActor,
    key: IdempotencyKey,
) -> CheckRun:
    run, created = await service.start_check(actor, submission_id, CheckType.SIMILARITY, key)
    request.state.stage = "outbox"
    request.state.check_id = run.id
    request.state.outcome = "queued" if created else "replayed"
    return run
