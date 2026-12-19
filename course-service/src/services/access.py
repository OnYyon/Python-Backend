"""Role and resource checks shared by detail and collection use cases."""

from uuid import UUID

from src.models import Actor, Course, CourseStatus, Role
from src.repository.contract import CourseRepository


def manages(actor: Actor, course: Course) -> bool:
    return course.id in actor.course_ids and (
        actor.role == Role.ADMIN
        or (actor.role == Role.PROFESSOR and actor.id == course.professor_id)
    )


async def visible(
    repo: CourseRepository,
    actor: Actor,
    course: Course,
) -> bool:
    if actor.role != Role.STUDENT:
        return manages(actor, course)

    return (
        course.id in actor.course_ids
        and course.status == CourseStatus.PUBLISHED
        and await repo.is_enrolled(course.id, actor.id)
    )


async def visible_courses(repo: CourseRepository, actor: Actor) -> list[Course]:
    return await repo.list_courses(
        course_ids=actor.course_ids,
        professor_id=actor.id if actor.role == Role.PROFESSOR else None,
        student_id=actor.id if actor.role == Role.STUDENT else None,
        status=CourseStatus.PUBLISHED if actor.role == Role.STUDENT else None,
    )


async def visible_ids(repo: CourseRepository, actor: Actor) -> set[UUID]:
    return {c.id for c in await visible_courses(repo, actor)}
