from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import Field

from src.models.common import Schema, Score


class GradeWrite(Schema):
    value: Score
    comment: Annotated[str, Field(max_length=4096)] = ""


class Grade(GradeWrite):
    id: UUID
    submission_id: UUID
    graded_by: UUID
    created_at: datetime
    updated_at: datetime
