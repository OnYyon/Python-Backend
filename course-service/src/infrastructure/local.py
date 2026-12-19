"""Demo identities only. Course grants are derived afresh on each request."""

from dataclasses import dataclass, replace
from typing import ClassVar
from uuid import UUID

from src.models import Actor, Role
from src.models.errors import ServiceError
from src.repository.contract import CourseRepository


@dataclass
class DemoTokens:
    repo: CourseRepository
    actors: ClassVar[dict[str, Actor]] = {
        "admin": Actor(UUID(int=1), Role.ADMIN),
        "professor": Actor(UUID(int=2), Role.PROFESSOR),
        "student": Actor(UUID(int=3), Role.STUDENT),
        "student2": Actor(UUID(int=4), Role.STUDENT),
    }

    async def validate(self, token: str) -> Actor:
        actor = self.actors.get(token)
        if actor is None:
            raise ServiceError(401, "TOKEN_INVALID", "Invalid demo token")
        async with self.repo.transaction():
            courses = await self.repo.list_courses()
            grants = {
                c.id
                for c in courses
                if actor.role == Role.ADMIN
                or (actor.role == Role.PROFESSOR and actor.id == c.professor_id)
                or (actor.role == Role.STUDENT and await self.repo.is_enrolled(c.id, actor.id))
            }
        return replace(actor, course_ids=frozenset(grants))
