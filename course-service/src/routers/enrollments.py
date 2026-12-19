from uuid import UUID

from fastapi import APIRouter, Response

from src.models import Page, Student
from src.routers.dependencies import CurrentActor, Limit, Offset
from src.routers.dependencies import EnrollmentsDependency as Service

router = APIRouter(prefix="/api/v1")


@router.get("/courses/{course_id}/students", tags=["Enrollments"], response_model=Page[Student])
async def students(
    course_id: UUID,
    service: Service,
    actor: CurrentActor,
    offset: Offset = 0,
    limit: Limit = 10,
) -> Page[Student]:
    return await service.students(actor, course_id, offset, limit)


@router.post("/courses/{course_id}/students/{student_id}", tags=["Enrollments"], status_code=204)
async def enroll(
    service: Service, actor: CurrentActor, course_id: UUID, student_id: UUID
) -> Response:
    await service.enroll(actor, course_id, student_id)
    return Response(status_code=204)


@router.delete("/courses/{course_id}/students/{student_id}", tags=["Enrollments"], status_code=204)
async def unenroll(
    service: Service, actor: CurrentActor, course_id: UUID, student_id: UUID
) -> Response:
    await service.unenroll(actor, course_id, student_id)
    return Response(status_code=204)
