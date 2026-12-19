from typing import ClassVar
from uuid import UUID

from src.models import Actor, Role, Student
from src.models.errors import ServiceError


class DemoTokens:
    actors: ClassVar[dict[str, Actor]] = {
        "admin": Actor(UUID(int=1), Role.ADMIN),
        "professor": Actor(UUID(int=2), Role.PROFESSOR),
        "student": Actor(UUID(int=3), Role.STUDENT),
    }

    async def validate(self, token: str) -> Actor:
        if token not in self.actors:
            raise ServiceError(401, "UNAUTHORIZED", "Invalid demo token")
        return self.actors[token]


class LocalDirectory:
    async def get_student(self, student_id: UUID) -> Student:
        return Student(id=student_id, display_name=f"Student {student_id}")
