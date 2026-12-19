from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.infrastructure.ports import TokenValidator
from src.models import Actor
from src.models.errors import ServiceError
from src.services.assessment.checks import ChecksService
from src.services.assessment.grades import GradesService
from src.services.assessment.submissions import SubmissionsService
from src.services.teaching.assignments import AssignmentsService
from src.services.teaching.courses import CoursesService
from src.services.teaching.enrollments import EnrollmentsService

bearer = HTTPBearer(auto_error=False)


async def authenticate(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Actor:
    validator: TokenValidator | None = request.app.state.validator

    if credentials is None:
        raise ServiceError(401, "TOKEN_MISSING", "Bearer token required")
    if validator is None:
        raise ServiceError(
            401,
            "TOKEN_INVALID",
            "Token validation unavailable",
            log_reason="validator_not_configured",
        )

    actor = await validator.validate(credentials.credentials)
    request.state.actor = actor
    return actor


async def check_actor(request: Request, actor: CurrentActor) -> Actor:
    retry = await request.app.state.check_limit.retry_after(str(actor.id))
    if retry:
        raise ServiceError(
            429,
            "CHECK_RATE_LIMIT",
            "Too many check requests",
            retry_after=retry,
        )

    return actor


def get_courses_service(request: Request) -> CoursesService:
    return CoursesService(request.app.state.repo)


def get_enrollments_service(request: Request) -> EnrollmentsService:
    return EnrollmentsService(request.app.state.repo)


def get_assignments_service(request: Request) -> AssignmentsService:
    return AssignmentsService(
        request.app.state.repo,
        request.app.state.assignment_cache,
    )


def get_submissions_service(request: Request) -> SubmissionsService:
    return SubmissionsService(request.app.state.repo)


def get_checks_service(request: Request) -> ChecksService:
    return ChecksService(request.app.state.repo)


def get_grades_service(request: Request) -> GradesService:
    return GradesService(request.app.state.repo)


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
CheckActor = Annotated[Actor, Depends(check_actor)]
