from datetime import datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import Field

from src.models.common import URI, Schema


class SubmissionStatus(StrEnum):
    SUBMITTED = "SUBMITTED"
    CHECKING = "CHECKING"
    CHECKED = "CHECKED"
    FAILED = "FAILED"


class SubmissionCreate(Schema):
    assignment_id: UUID
    source_url: URI
    source_revision: Annotated[str, Field(min_length=1, max_length=128)]


class Submission(SubmissionCreate):
    id: UUID
    student_id: UUID
    status: SubmissionStatus
    submitted_at: datetime
