from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.models import Actor
from src.services.assignments import AssignmentsService
from src.services.checks import ChecksService
from src.services.courses import CoursesService
from src.services.enrollments import EnrollmentsService
from src.services.grades import GradesService
from src.services.submissions import SubmissionsService

bearer = HTTPBearer(auto_error=False)


async def authenticate(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
) -> Actor:
    raise NotImplementedError("Course Service is a scaffold")


def get_courses_service(request: Request) -> CoursesService:
    raise NotImplementedError("Course Service is a scaffold")


def get_enrollments_service(request: Request) -> EnrollmentsService:
    raise NotImplementedError("Course Service is a scaffold")


def get_assignments_service(request: Request) -> AssignmentsService:
    raise NotImplementedError("Course Service is a scaffold")


def get_submissions_service(request: Request) -> SubmissionsService:
    raise NotImplementedError("Course Service is a scaffold")


def get_checks_service(request: Request) -> ChecksService:
    raise NotImplementedError("Course Service is a scaffold")


def get_grades_service(request: Request) -> GradesService:
    raise NotImplementedError("Course Service is a scaffold")


CurrentActor = Annotated[Actor, Depends(authenticate)]
CoursesDependency = Annotated[CoursesService, Depends(get_courses_service)]
EnrollmentsDependency = Annotated[EnrollmentsService, Depends(get_enrollments_service)]
AssignmentsDependency = Annotated[AssignmentsService, Depends(get_assignments_service)]
SubmissionsDependency = Annotated[SubmissionsService, Depends(get_submissions_service)]
ChecksDependency = Annotated[ChecksService, Depends(get_checks_service)]
GradesDependency = Annotated[GradesService, Depends(get_grades_service)]
Offset = Annotated[int, Query(ge=0)]
Limit = Annotated[int, Query(ge=1, le=100)]
IdempotencyKey = Annotated[UUID, Header(alias="Idempotency-Key")]
Sort = Annotated[str, Query(pattern="^[a-z_]+:(asc|desc)$")]
