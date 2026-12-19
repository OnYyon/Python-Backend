from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from src.models import CheckRun, CheckStatus, CheckType
from src.services.assessment.checks import submission_status


@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [
        (CheckStatus.FAILED, CheckStatus.QUEUED, "CHECKING"),
        (CheckStatus.FAILED, CheckStatus.PASSED, "CHECKED"),
        (CheckStatus.PASSED, CheckStatus.FAILED, "FAILED"),
    ],
)
def test_recheck(first: CheckStatus, second: CheckStatus, expected: str) -> None:
    original = CheckRun(
        id=uuid4(),
        submission_id=uuid4(),
        status=first,
        type=CheckType.CODE,
        created_at=datetime.now(UTC),
    )
    retry = original.model_copy(
        update={
            "id": uuid4(),
            "created_at": original.created_at + timedelta(seconds=1),
            "status": second,
        }
    )
    assert submission_status([retry, original]) == expected
