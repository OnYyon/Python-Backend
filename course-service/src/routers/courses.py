from uuid import UUID

from fastapi import APIRouter, Response

from src.models import Course, CourseCreate, CoursePatch, CourseStatus, CourseUpdate, Page
from src.routers.dependencies import CoursesDependency as Service
from src.routers.dependencies import CurrentActor, IdempotencyKey, Limit, Offset, Sort

router = APIRouter(prefix="/api/v1")


@router.get(
    "/courses",
    tags=["Courses"],
    response_model=Page[Course]
)
async def courses(
    service: Service,
    actor: CurrentActor,
    offset: Offset = 0,
    limit: Limit = 10,
    sort: Sort = "created_at:desc",
    status: CourseStatus | None = None,
    professor_id: UUID | None = None,
) -> Page[Course]:
    raise NotImplementedError("Course Service is a scaffold")

@router.post(
    "/courses",
    tags=["Courses"],
    response_model=Course,
    status_code=201
)
async def create_course(
    service: Service,
    actor: CurrentActor,
    data: CourseCreate,
    key: IdempotencyKey,
) -> Course:
    raise NotImplementedError("Course Service is a scaffold")

@router.get(
    "/courses/{course_id}",
    tags=["Courses"],
    response_model=Course
)
async def course(
    course_id: UUID,
    service: Service,
    actor: CurrentActor,
) -> Course:
    raise NotImplementedError("Course Service is a scaffold")

@router.patch(
    "/courses/{course_id}",
    tags=["Courses"],
    response_model=Course
)
async def patch_course(
    course_id: UUID, 
    service: Service,
    actor: CurrentActor,
    data: CoursePatch,
) -> Course:
    raise NotImplementedError("Course Service is a scaffold")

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
    raise NotImplementedError("Course Service is a scaffold")

@router.delete(
    "/courses/{course_id}",
    tags=["Courses"],
    status_code=204,
)
async def delete_course(service: Service, actor: CurrentActor, course_id: UUID) -> Response:
    raise NotImplementedError("Course Service is a scaffold")
