from uuid import UUID

from src.models.common import Schema


class Student(Schema):
    """Reference to an enrolled account. Profiles belong to the identity provider."""

    id: UUID
