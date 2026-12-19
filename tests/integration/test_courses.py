from uuid import UUID, uuid4

from httpx2 import AsyncClient


async def test_enrollment(api: AsyncClient, course: str) -> None:
    student = {"Authorization": "Bearer student"}
    assert (await api.get(course, headers=student)).status_code == 404
    data = (await api.get(course)).json()
    payload = {k: data[k] for k in ("title", "description", "professor_id")}
    assert (await api.put(course, json={**payload, "status": "PUBLISHED"})).status_code == 200
    member = f"{course}/students/{UUID(int=3)}"
    assert (await api.post(member)).status_code == 204
    assert (await api.post(member)).status_code == 409
    assert (await api.get(course, headers=student)).status_code == 200
    assert (await api.get(course + "/students")).json()["data"][0]["id"] == str(UUID(int=3))
    assert (await api.delete(course)).status_code == 409
    assert (await api.delete(member)).status_code == 204
    assert (await api.get(course, headers=student)).status_code == 404
    assert (await api.delete(course)).status_code == 204


async def test_creation_key(api: AsyncClient, course: str) -> None:
    data = (await api.get(course)).json()
    payload = {k: data[k] for k in ("title", "description", "professor_id")}
    assert (await api.post("courses", json=payload)).status_code == 400
    headers = {"Idempotency-Key": str(uuid4())}
    first = await api.post("courses", json=payload, headers=headers)
    assert first.status_code == 201
    assert (await api.post("courses", json=payload, headers=headers)).json() == first.json()
    payload["title"] = "Changed"
    assert (await api.post("courses", json=payload, headers=headers)).status_code == 409


async def test_course_list(api: AsyncClient, course: str) -> None:
    response = await api.get("courses", params={"sort": "title:asc", "limit": 100})
    assert response.status_code == 200
    titles = [item["title"] for item in response.json()["data"]]
    assert titles == sorted(titles)
    assert course.split("/")[-1] in [item["id"] for item in response.json()["data"]]
    assert (await api.get("courses?sort=missing:asc")).status_code == 400
    assert (await api.patch(course, json={})).status_code == 400
