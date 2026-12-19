from uuid import UUID

from fastapi import APIRouter, Response

from src.models import Assignment, AssignmentCreate, AssignmentPatch, Page
from src.routers.dependencies import AssignmentsDependency as Service
from src.routers.dependencies import CurrentActor, IdempotencyKey, Limit, Offset

router = APIRouter(prefix="/api/v1")


@router.get(
    "/assignments",
    tags=["Assignments"],
    response_model=Page[Assignment],
    response_model_exclude_none=True,
)
async def assignments(
    service: Service,
    actor: CurrentActor,
    course_id: UUID | None = None,
    offset: Offset = 0,
    limit: Limit = 10,
) -> Page[Assignment]:
    return await service.list_assignments(actor, course_id, offset, limit)


@router.post(
    "/assignments",
    tags=["Assignments"],
    response_model=Assignment,
    response_model_exclude_none=True,
    status_code=201,
)
async def create_assignment(
    service: Service,
    actor: CurrentActor,
    data: AssignmentCreate,
    key: IdempotencyKey,
) -> Assignment:
    return await service.create_assignment(actor, data, key)


@router.get(
    "/assignments/{assignment_id}",
    tags=["Assignments"],
    response_model=Assignment,
    response_model_exclude_none=True,
)
async def assignment(
    assignment_id: UUID,
    service: Service,
    actor: CurrentActor,
) -> Assignment:
    return await service.get_assignment(actor, assignment_id)


@router.patch(
    "/assignments/{assignment_id}",
    tags=["Assignments"],
    response_model=Assignment,
    response_model_exclude_none=True,
)
async def patch_assignment(
    assignment_id: UUID,
    service: Service,
    actor: CurrentActor,
    data: AssignmentPatch,
) -> Assignment:
    return await service.update_assignment(actor, assignment_id, data)


@router.delete("/assignments/{assignment_id}", tags=["Assignments"], status_code=204)
async def delete_assignment(
    assignment_id: UUID,
    service: Service,
    actor: CurrentActor,
) -> Response:
    await service.delete_assignment(actor, assignment_id)
    return Response(status_code=204)
