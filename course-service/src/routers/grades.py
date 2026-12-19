from uuid import UUID

from fastapi import APIRouter

from src.models import Grade, GradeWrite
from src.routers.dependencies import CurrentActor
from src.routers.dependencies import GradesDependency as Service

router = APIRouter(prefix="/api/v1")


@router.get(
    "/submissions/{submission_id}/grade",
    tags=["Submissions"],
    response_model=Grade
)
async def grade(service: Service, actor: CurrentActor, submission_id: UUID) -> Grade:
    raise NotImplementedError("Course Service is a scaffold")


@router.put(
    "/submissions/{submission_id}/grade",
    tags=["Submissions"],
    response_model=Grade
)
async def write_grade(
    service: Service, actor: CurrentActor, submission_id: UUID, data: GradeWrite
) -> Grade:
    raise NotImplementedError("Course Service is a scaffold")
