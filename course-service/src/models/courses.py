from datetime import datetime
from enum import StrEnum
from uuid import UUID

from src.models.common import Description, Patch, Schema, Title


class CourseStatus(StrEnum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    COMPLETED = "COMPLETED"
    ARCHIVED = "ARCHIVED"


class CourseCreate(Schema):
    title: Title
    description: Description
    professor_id: UUID


class CourseUpdate(CourseCreate):
    status: CourseStatus


class CoursePatch(Patch):
    title: Title | None = None
    description: Description | None = None
    professor_id: UUID | None = None
    status: CourseStatus | None = None


class Course(CourseUpdate):
    id: UUID
    created_at: datetime
    updated_at: datetime
