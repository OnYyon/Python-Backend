from uuid import uuid4

from httpx2 import AsyncClient


async def test_attempt_limit(api: AsyncClient, submission: str, assignment: str) -> None:
    api.headers["Authorization"] = "Bearer student"
    data = {
        "assignment_id": assignment,
        "source_url": "https://example.org/python",
        "source_revision": "second",
    }
    for _ in range(2):
        assert (
            await api.post("submissions", headers={"Idempotency-Key": str(uuid4())}, json=data)
        ).status_code == 201
    response = await api.post("submissions", headers={"Idempotency-Key": str(uuid4())}, json=data)
    assert response.status_code == 409
    assert response.json()["code"] == "ATTEMPTS_EXHAUSTED"
    assert (await api.get(submission)).json()["source_revision"] == "abc123"
    api.headers["Authorization"] = "Bearer student2"
    assert (await api.get(submission)).status_code == 403


async def test_grade(api: AsyncClient, submission: str) -> None:
    path = submission + "/grade"
    grade = await api.put(path, json={"value": 60})
    assert grade.status_code == 200
    assert (await api.put(path, json={"value": 85})).json()["id"] == grade.json()["id"]
    api.headers["Authorization"] = "Bearer student"
    assert (await api.put(path, json={"value": 100})).status_code == 403
    assert (await api.get(path)).json()["value"] == 85
    assert submission.split("/")[-1] in [
        row["id"] for row in (await api.get("submissions?limit=100")).json()["data"]
    ]
