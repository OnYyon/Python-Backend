from datetime import UTC, datetime
from uuid import uuid4

import httpx2
import pytest
from pydantic import AnyHttpUrl
from src.infrastructure.checks import CheckPublisher
from src.infrastructure.config import Settings
from src.infrastructure.http.resilience import CircuitOpenError, TransientError
from src.models import CheckRun, CheckStatus, CheckType


async def test_retry_preserves_id(caplog: pytest.LogCaptureFixture) -> None:
    keys = []

    def receive(request: httpx2.Request) -> httpx2.Response:
        keys.append(request.headers["Idempotency-Key"])
        return httpx2.Response(503)

    settings = Settings(
        check_queue_url=AnyHttpUrl("http://mock/checks"),
        check_backoff=0.001,
        check_retries=1,
        check_failure_threshold=1,
    )
    run = CheckRun(
        id=uuid4(),
        submission_id=uuid4(),
        status=CheckStatus.QUEUED,
        type=CheckType.CODE,
        created_at=datetime.now(UTC),
    )
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(receive)) as client:
        publisher = CheckPublisher(client, settings)
        with pytest.raises(TransientError):
            await publisher.publish(run)
        with pytest.raises(CircuitOpenError):
            await publisher.publish(run)
    assert keys == [str(run.id)] * 2
    assert f"check_id={run.id} attempt=1/2 reason=http_503" in caplog.text
    assert "reason=retries_exhausted" in caplog.text
    assert "reason=circuit_open" in caplog.text
