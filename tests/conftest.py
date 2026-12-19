from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from httpx2 import AsyncClient


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def course(api: AsyncClient) -> str:
    api.headers["Authorization"] = "Bearer admin"
    response = await api.post(
        "courses",
        headers={"Idempotency-Key": str(uuid4())},
        json={"title": "Python", "description": "Lab 8", "professor_id": str(UUID(int=2))},
    )
    assert response.status_code == 201, response.text
    return "courses/" + response.json()["id"]


@pytest.fixture
async def assignment(api: AsyncClient, course: str) -> str:
    assert (await api.patch(course, json={"status": "PUBLISHED"})).status_code == 200
    assert (await api.post(f"{course}/students/{UUID(int=3)}")).status_code == 204
    api.headers["Authorization"] = "Bearer professor"
    now = datetime.now(UTC)
    response = await api.post(
        "assignments",
        headers={"Idempotency-Key": str(uuid4())},
        json={
            "course_id": course.split("/")[-1],
            "title": "Functions",
            "description": "Exercise",
            "attempts_limit": 3,
            "starts_at": (now - timedelta(hours=1)).isoformat(),
            "ends_at": (now + timedelta(days=1)).isoformat(),
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


@pytest.fixture
async def submission(api: AsyncClient, assignment: str) -> str:
    api.headers["Authorization"] = "Bearer student"
    response = await api.post(
        "submissions",
        headers={"Idempotency-Key": str(uuid4())},
        json={
            "assignment_id": assignment,
            "source_url": "https://example.org/python",
            "source_revision": "abc123",
        },
    )
    assert response.status_code == 201, response.text
    api.headers["Authorization"] = "Bearer professor"
    return "submissions/" + response.json()["id"]
