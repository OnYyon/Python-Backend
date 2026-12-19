from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID


class Role(StrEnum):
    ADMIN = "ADMIN"
    PROFESSOR = "PROFESSOR"
    STUDENT = "STUDENT"


@dataclass(frozen=True)
class Actor:
    id: UUID
    role: Role
    course_ids: frozenset[UUID] = frozenset()
