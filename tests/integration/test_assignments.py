from datetime import UTC, datetime, timedelta
from uuid import uuid4

from httpx2 import AsyncClient


async def test_active_assignment(api: AsyncClient, assignment: str, course: str) -> None:
    path = "assignments/" + assignment
    assert (await api.delete(path)).status_code == 409
    api.headers["Authorization"] = "Bearer student"
    response = await api.get("assignments", params={"course_id": course.split("/")[-1]})
    assert response.json()["data"][0]["id"] == assignment
    assert (await api.get(path)).json()["title"] == "Functions"
    api.headers["Authorization"] = "Bearer student2"
    assert (await api.get(path)).status_code == 404


async def test_edit_before_start(api: AsyncClient, course: str) -> None:
    now = datetime.now(UTC)
    created = await api.post(
        "assignments",
        headers={"Idempotency-Key": str(uuid4())},
        json={
            "course_id": course.split("/")[-1],
            "title": "Draft",
            "description": "Example",
            "attempts_limit": 3,
            "starts_at": (now + timedelta(days=1)).isoformat(),
            "ends_at": (now + timedelta(days=3)).isoformat(),
        },
    )
    assert created.status_code == 201, created.text
    path = "assignments/" + created.json()["id"]
    assert (await api.get(path)).json()["title"] == "Draft"
    assert (await api.patch(path, json={"title": "Ready"})).status_code == 200
    assert (await api.get(path)).json()["title"] == "Ready"
    assert (await api.delete(path)).status_code == 204
    assert (await api.get(path)).status_code == 404
