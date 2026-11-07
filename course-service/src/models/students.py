from uuid import UUID

from src.models.common import Schema, Title


class Student(Schema):
    id: UUID
    display_name: Title
