from uuid import UUID

from fastapi import APIRouter, Response

from src.models import (
    Course,
    CourseCreate,
    CoursePatch,
    CourseStatus,
    CourseUpdate,
    Page,
)
from src.routers.dependencies import CoursesDependency as Service
from src.routers.dependencies import CurrentActor, IdempotencyKey, Limit, Offset, Sort

router = APIRouter(prefix="/api/v1")


@router.get("/courses", tags=["Courses"], response_model=Page[Course])
async def courses(
    service: Service,
    actor: CurrentActor,
    offset: Offset = 0,
    limit: Limit = 10,
    sort: Sort = "created_at:desc",
    status: CourseStatus | None = None,
    professor_id: UUID | None = None,
) -> Page[Course]:
    return await service.list_courses(actor, offset, limit, sort, status, professor_id)


@router.post("/courses", tags=["Courses"], response_model=Course, status_code=201)
async def create_course(
    service: Service,
    actor: CurrentActor,
    data: CourseCreate,
    key: IdempotencyKey,
) -> Course:
    return await service.create_course(actor, data, key)


@router.get("/courses/{course_id}", tags=["Courses"], response_model=Course)
async def course(
    course_id: UUID,
    service: Service,
    actor: CurrentActor,
) -> Course:
    return await service.get_course(actor, course_id)


@router.patch("/courses/{course_id}", tags=["Courses"], response_model=Course)
async def patch_course(
    course_id: UUID,
    service: Service,
    actor: CurrentActor,
    data: CoursePatch,
) -> Course:
    return await service.update_course(actor, course_id, data)


@router.put(
    "/courses/{course_id}",
    tags=["Courses"],
    response_model=Course,
)
async def put_course(
    course_id: UUID,
    service: Service,
    actor: CurrentActor,
    data: CourseUpdate,
) -> Course:
    return await service.update_course(actor, course_id, data)


@router.delete(
    "/courses/{course_id}",
    tags=["Courses"],
    status_code=204,
)
async def delete_course(
    service: Service,
    actor: CurrentActor,
    course_id: UUID,
) -> Response:
    await service.delete_course(actor, course_id)
    return Response(status_code=204)
