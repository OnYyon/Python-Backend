"""Role and resource checks shared by detail and collection use cases."""

from uuid import UUID

from src.models import Actor, Course, CourseStatus, Role
from src.repository.contract import CourseRepository


def manages(actor: Actor, course: Course) -> bool:
    return course.id in actor.course_ids and (
        actor.role == Role.ADMIN
        or (actor.role == Role.PROFESSOR and actor.id == course.professor_id)
    )


async def visible(repo: CourseRepository, actor: Actor, course: Course) -> bool:
    if actor.role != Role.STUDENT:
        return manages(actor, course)
    return (
        course.id in actor.course_ids
        and course.status == CourseStatus.PUBLISHED
        and await repo.is_enrolled(course.id, actor.id)
    )


async def visible_ids(repo: CourseRepository, actor: Actor) -> set[UUID]:
    return {c.id for c in await repo.list_courses() if await visible(repo, actor, c)}
