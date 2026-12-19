from uuid import UUID

from fastapi import APIRouter, Response

from src.models import Page, Student
from src.routers.dependencies import CurrentActor, Limit, Offset
from src.routers.dependencies import EnrollmentsDependency as Service

router = APIRouter(prefix="/api/v1")


@router.get(
    "/courses/{course_id}/students",
    tags=["Enrollments"],
    response_model=Page[Student]
)
async def students(
    service: Service, actor: CurrentActor, course_id: UUID, offset: Offset = 0, limit: Limit = 10
) -> Page[Student]:
    raise NotImplementedError("Course Service is a scaffold")


@router.post(
    "/courses/{course_id}/students/{student_id}",
    tags=["Enrollments"],
    status_code=204
)
async def enroll(
    service: Service, actor: CurrentActor, course_id: UUID, student_id: UUID
) -> Response:
    raise NotImplementedError("Course Service is a scaffold")


@router.delete(
    "/courses/{course_id}/students/{student_id}",
    tags=["Enrollments"],
    status_code=204
)
async def unenroll(
    service: Service, actor: CurrentActor, course_id: UUID, student_id: UUID
) -> Response:
    raise NotImplementedError("Course Service is a scaffold")
