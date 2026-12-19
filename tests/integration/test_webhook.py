import hmac
import json
from time import time
from uuid import uuid4

import pytest
from httpx2 import AsyncClient
from src.infrastructure.config import Settings


@pytest.mark.parametrize(("passed", "status"), [(True, "CHECKED"), (False, "FAILED")])
async def test_check_result(
    api: AsyncClient, submission: str, settings: Settings, passed: bool, status: str
) -> None:
    path = submission + "/checks"
    key = {"Idempotency-Key": str(uuid4())}
    run = await api.post(path + "/code", headers=key)
    assert run.status_code == 202
    assert (await api.post(path + "/code", headers=key)).json() == run.json()
    assert (await api.get(submission)).json()["status"] == "CHECKING"
    assert settings.webhook_secret
    secret = settings.webhook_secret.get_secret_value().encode()
    timestamp = str(int(time()))
    headers = {"X-Timestamp": timestamp, "Content-Type": "application/json", "X-Signature": "bad"}
    event = {"check_id": run.json()["id"], "passed": passed, "score": 70, "result": {"mock": True}}
    body = json.dumps(event).encode()
    assert (await api.post("webhooks/checks", content=body, headers=headers)).status_code == 401
    for score, expected in [(70, 204), (70, 204), (99, 409)]:
        body = json.dumps({**event, "score": score}).encode()
        digest = hmac.digest(secret, timestamp.encode() + b"." + body, "sha256")
        headers["X-Signature"] = "sha256=" + digest.hex()
        response = await api.post("webhooks/checks", content=body, headers=headers)
        assert response.status_code == expected, response.text
    assert (await api.get(path)).json()[0]["score"] == 70
    assert (await api.get(submission)).json()["status"] == status
