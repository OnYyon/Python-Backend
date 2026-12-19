from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import StrictBool

from src.models.common import Schema, Score


class CheckType(StrEnum):
    CODE = "CODE"
    SIMILARITY = "SIMILARITY"


class CheckStatus(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    PASSED = "PASSED"
    FAILED = "FAILED"


class CheckRun(Schema):
    id: UUID
    submission_id: UUID
    type: CheckType
    status: CheckStatus
    score: Score | None = None
    result: dict[str, object] | None = None
    created_at: datetime
    completed_at: datetime | None = None


class CheckResult(Schema):
    check_id: UUID
    passed: StrictBool
    score: Score
    result: dict[str, object]
