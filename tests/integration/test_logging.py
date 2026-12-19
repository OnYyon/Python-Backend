import logging
from uuid import uuid4

import pytest
from httpx2 import AsyncClient


async def test_auth_failure_logs_only_reason(
    api: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    token = str(uuid4())
    response = await api.get("courses", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert "stage=authentication" in caplog.text
    assert "reason=unknown_demo_token" in caplog.text
    assert f"request_id={response.headers['X-Request-ID']}" in caplog.text
    assert "log_reason" not in response.json()
    assert token not in caplog.text


async def test_validation_and_access_logs(
    api: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    private = str(uuid4())
    headers = {"Authorization": "Bearer student", "Idempotency-Key": str(uuid4())}
    data = {"title": private, "description": private, "professor_id": str(uuid4())}
    response = await api.post("courses", headers=headers, json=data)
    assert response.status_code == 403
    assert "stage=authorization" in caplog.text
    assert "role=STUDENT" in caplog.text
    assert "reason=admin_required" in caplog.text
    assert "admin_required" not in response.text

    data["professor_id"] = private + "-invalid"
    response = await api.post("courses", headers=headers, json=data)
    assert response.status_code == 400
    assert "stage=validation" in caplog.text
    assert "body.professor_id:uuid_parsing" in caplog.text
    assert private not in caplog.text


async def test_trace_check(
    api: AsyncClient, submission: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, "uvicorn.error")
    headers = {"Idempotency-Key": str(uuid4())}
    response = await api.post(submission + "/checks/code", headers=headers)
    assert response.status_code == 202
    check_id = response.json()["id"]
    assert f"check_id={check_id} stage=outbox outcome=queued" in caplog.text
    await api.post(submission + "/checks/code", headers=headers)
    assert f"check_id={check_id} stage=outbox outcome=replayed" in caplog.text
    signature = str(uuid4())
    response = await api.post(
        "webhooks/checks",
        headers={"X-Timestamp": "invalid", "X-Signature": signature},
        json={"check_id": check_id, "passed": True, "score": 90, "result": {}},
    )
    assert response.status_code == 401
    assert f"check_id={check_id} stage=webhook" in caplog.text
    assert "reason=invalid_timestamp" in caplog.text
    assert signature not in caplog.text


async def test_hidden_course_keeps_reason_private(
    api: AsyncClient, course: str, caplog: pytest.LogCaptureFixture
) -> None:
    response = await api.get(course, headers={"Authorization": "Bearer student2"})
    assert response.status_code == 404
    assert "stage=authorization" in caplog.text
    assert "reason=course_grant_missing" in caplog.text
    assert "course_grant_missing" not in response.text


async def test_missing_route(api: AsyncClient, caplog: pytest.LogCaptureFixture) -> None:
    response = await api.get("missing")
    assert response.status_code == 404
    assert "stage=routing" in caplog.text
