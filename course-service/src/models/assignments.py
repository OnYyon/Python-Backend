from datetime import datetime
from uuid import UUID

from pydantic import AwareDatetime

from src.models.common import URI, Attempts, LongDescription, Patch, Schema, Title


class AssignmentCreate(Schema):
    title: Title
    description: LongDescription
    course_id: UUID
    attempts_limit: Attempts
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    material_url: URI | None = None


class AssignmentPatch(Patch):
    title: Title | None = None
    description: LongDescription | None = None
    attempts_limit: Attempts | None = None
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    material_url: URI | None = None


class Assignment(AssignmentCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime
