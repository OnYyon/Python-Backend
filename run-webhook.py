import hmac
import json
import os
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4

import httpx2
from dotenv import load_dotenv

from mock_checker.delivery import CheckCommand, result_body

STATE = Path(__file__).with_name(".webhook-demo.json")


def get_check(api: httpx2.Client) -> dict:
    if STATE.exists():
        saved = json.loads(STATE.read_text())
        api.headers["Authorization"] = "Bearer professor"
        response = api.get(f"submissions/{saved['submission_id']}/checks")
        if response.status_code != 404:
            response.raise_for_status()
            for check in response.json():
                if check["id"] == saved["id"]:
                    return check

    def create(path: str, data: dict | None = None) -> dict:
        response = api.post(path, json=data, headers={"Idempotency-Key": str(uuid4())})
        response.raise_for_status()
        return response.json()

    api.headers["Authorization"] = "Bearer admin"
    course = create(
        "courses",
        {
            "title": "Webhook demo",
            "description": "Swagger",
            "professor_id": str(UUID(int=2)),
        },
    )
    path = f"courses/{course['id']}"
    api.patch(path, json={"status": "PUBLISHED"}).raise_for_status()
    api.post(f"{path}/students/{UUID(int=3)}").raise_for_status()

    api.headers["Authorization"] = "Bearer professor"
    now = datetime.now(UTC)
    assignment = create(
        "assignments",
        {
            "course_id": course["id"],
            "title": "Webhook demo",
            "description": "Code check",
            "attempts_limit": 3,
            "starts_at": (now - timedelta(hours=1)).isoformat(),
            "ends_at": (now + timedelta(days=1)).isoformat(),
        },
    )
    api.headers["Authorization"] = "Bearer student"
    submission = create(
        "submissions",
        {
            "assignment_id": assignment["id"],
            "source_url": "https://example.org/python",
            "source_revision": "abc123",
        },
    )
    api.headers["Authorization"] = "Bearer professor"
    check = create(f"submissions/{submission['id']}/checks/code")
    STATE.write_text(json.dumps({"submission_id": submission["id"], "id": check["id"]}))
    return check


def main() -> None:
    load_dotenv()
    if os.getenv("DEMO_AUTH", "").lower() != "true" or not os.getenv("WEBHOOK_SECRET"):
        raise SystemExit("Укажите DEMO_AUTH=true и WEBHOOK_SECRET в .env")

    with httpx2.Client(base_url="http://127.0.0.1:8000/api/v1/", trust_env=False) as api:
        check = get_check(api)

    if check["status"] in ("PASSED", "FAILED"):
        event = {
            "check_id": check["id"],
            "passed": check["status"] == "PASSED",
            "score": check["score"],
            "result": check["result"],
        }
    else:
        command = CheckCommand.model_validate({**check, "status": "QUEUED"})
        fail = os.getenv("MOCK_CHECKER_FAIL", "").lower() == "true"
        event = json.loads(result_body(command, fail))

    body = json.dumps(event, separators=(",", ":"))
    timestamp = str(int(time.time()))
    secret = os.environ["WEBHOOK_SECRET"].encode()
    signature = hmac.digest(secret, f"{timestamp}.{body}".encode(), "sha256")
    print("X-Timestamp:", timestamp)
    print("X-Signature: sha256=" + signature.hex())
    print(body)


if __name__ == "__main__":
    try:
        main()
    except httpx2.HTTPStatusError as exc:
        raise SystemExit(
            f"{exc.response.status_code} {exc.request.url} {exc.response.text}"
        ) from None
    except httpx2.RequestError as exc:
        raise SystemExit(f"API недоступен: {exc}") from None
