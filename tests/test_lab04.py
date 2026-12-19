import asyncio
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from src.app import create_app
from src.infrastructure.auth.demo import DemoTokens
from src.infrastructure.config import Settings
from src.models import CheckRun, CheckType, CourseCreate, SubmissionStatus
from src.repository.memory import MemoryRepository
from src.services.assessment.checks import ChecksService
from src.services.assessment.outbox import dispatch_pending
from src.services.teaching.courses import CoursesService

admin = DemoTokens.actors["admin"]
professor = DemoTokens.actors["professor"]
student = DemoTokens.actors["student"]
course_data = CourseCreate(title="Python", description="Lab", professor_id=professor.id)


def test_isolated_service() -> None:
    async def scenario() -> None:
        repo = MemoryRepository()
        service = CoursesService(repo)
        key = uuid4()
        first, second = await asyncio.gather(
            *(service.create_course(admin, course_data, key) for _ in range(2))
        )
        assert first == second
        scoped = await DemoTokens(repo).validate("admin")
        first.title = "Detached"
        assert (await service.get_course(scoped, first.id)).title == "Python"
        with pytest.raises(asyncio.CancelledError):
            async with repo.transaction():
                await repo.delete_course(first.id)
                raise asyncio.CancelledError
        assert (await service.list_courses(scoped, 0, 10, "title:asc", None, None)).data == [second]

    asyncio.run(scenario())


def client(repo: MemoryRepository, demo: bool = True) -> AsyncClient:
    app = create_app(Settings(demo_auth=demo, jwt_secret=None), repository=repo)
    return AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test/api/v1/",
        headers={"Authorization": "Bearer admin"},
    )


def key() -> dict[str, str]:
    return {"Idempotency-Key": str(uuid4())}


def test_auth_disabled() -> None:
    async def scenario() -> None:
        async with client(MemoryRepository(), False) as api:
            assert (await api.get("courses")).status_code == 401

    asyncio.run(scenario())


def test_course_management() -> None:
    async def scenario() -> None:
        async with client(MemoryRepository()) as api:
            assert (await api.get("http://test/service/")).json() == {"healthy": True}
            payload = course_data.model_dump(mode="json")
            missing_key = await api.post("courses", json=payload)
            assert missing_key.status_code == 400
            assert missing_key.headers["content-type"] == "application/problem+json"
            assert missing_key.json()["code"] == "BAD_REQUEST"
            header = key()
            response = await api.post("courses", json=payload, headers=header)
            assert response.status_code == 201
            course = "courses/" + response.json()["id"]
            assert (await api.get(course)).json() == response.json()
            assert (
                await api.get(course, headers={"Authorization": "Bearer student"})
            ).status_code == 404
            assert (
                await api.post("courses", json={**payload, "title": "Other"}, headers=header)
            ).status_code == 409
            assert (await api.patch(course, json={})).status_code == 400
            assert (await api.patch(course, json={"title": None})).status_code == 400
            assert (await api.get("courses?sort=bad:asc")).status_code == 400
            assert (
                await api.put(course, json={**payload, "status": "PUBLISHED"})
            ).status_code == 200
            group = course + "/students"
            path = group + "/" + str(student.id)
            assert (await api.post(path)).status_code == 204
            assert (await api.post(path)).status_code == 409
            assert (await api.get(group)).json()["data"][0]["id"] == str(student.id)
            assert (await api.delete(course)).status_code == 409
            assert (await api.delete(path)).status_code == 204
            assert (await api.delete(course)).status_code == 204
            assert (await api.get(course)).status_code == 404

    asyncio.run(scenario())


async def prepare(api: AsyncClient) -> UUID:
    response = await api.post("courses", json=course_data.model_dump(mode="json"), headers=key())
    cid = response.json()["id"]
    course = "courses/" + cid
    assert (await api.get(course, headers={"Authorization": "Bearer student"})).status_code == 404
    assert (await api.patch(course, json={"status": "PUBLISHED"})).status_code == 200
    assert (await api.post(course + "/students/" + str(student.id))).status_code == 204
    api.headers["Authorization"] = "Bearer professor"
    assert (await api.patch(course, json={"professor_id": str(uuid4())})).status_code == 403
    now = datetime.now(UTC)
    payload = {
        "course_id": cid,
        "title": "Lab",
        "description": "Example",
        "attempts_limit": 3,
        "starts_at": (now + timedelta(days=1)).isoformat(),
        "ends_at": (now + timedelta(days=2)).isoformat(),
    }
    created = await api.post("assignments", json=payload, headers=key())
    path = "assignments/" + created.json()["id"]
    assert (await api.patch(path, json={"title": "New"})).status_code == 200
    assert (await api.delete(path)).status_code == 204
    payload["starts_at"] = (now - timedelta(days=1)).isoformat()
    created = await api.post("assignments", json=payload, headers=key())
    aid = created.json()["id"]
    assert (await api.delete("assignments/" + aid)).status_code == 409
    api.headers["Authorization"] = "Bearer student"
    assert (await api.get("assignments", params={"course_id": cid})).json()["data"][0]["id"] == aid
    assert (await api.get("assignments/" + aid)).status_code == 200
    data = {
        "assignment_id": aid,
        "source_url": "https://example.org/repo",
        "source_revision": "abc",
    }
    header = key()
    first = await api.post("submissions", json=data, headers=header)
    assert first.status_code == 201
    assert (await api.post("submissions", json=data, headers=header)).json() == first.json()
    results = await asyncio.gather(
        *(api.post("submissions", json=data, headers=key()) for _ in range(3))
    )
    assert sorted(r.status_code for r in results) == [201, 201, 409]
    return UUID(first.json()["id"])


def test_checks_and_grades() -> None:
    async def scenario() -> None:
        repo = MemoryRepository()
        async with client(repo) as api:
            path = "submissions/" + str(await prepare(api))
            assert (await api.get(path)).status_code == 200
            assert (await api.put(path + "/grade", json={"value": 20})).status_code == 403
            api.headers["Authorization"] = "Bearer professor"
            assert (await api.get("submissions?limit=1")).json()["pagination"]["total"] == 3
            for kind in ("code", "similarity"):
                header = key()
                url = path + "/checks/" + kind
                result = await api.post(url, headers=header)
                assert result.status_code == 202
                assert (await api.post(url, headers=header)).json() == result.json()
            assert len((await api.get(path + "/checks")).json()) == 2
            grade = await api.put(path + "/grade", json={"value": 20})
            revised = await api.put(path + "/grade", json={"value": 90})
            assert grade.json()["id"] == revised.json()["id"]
            api.headers["Authorization"] = "Bearer student"
            assert (await api.get(path + "/grade")).json()["value"] == 90

        async def offline(run: CheckRun) -> None:
            raise ConnectionError(str(run.id))

        with pytest.raises(ExceptionGroup) as batch:
            await dispatch_pending(repo, offline)
        assert len(batch.value.exceptions) == 2
        async with repo.transaction():
            assert len(await repo.pending()) == 2

        sent = []

        async def publish(run: CheckRun) -> None:
            sent.append(run.id)
            if len(sent) == 1:
                raise TimeoutError

        with pytest.raises(TimeoutError):
            await dispatch_pending(repo, publish)
        async with repo.transaction():
            assert [run.id for run in await repo.pending()] == [sent[0]]
        await dispatch_pending(repo, publish)
        await dispatch_pending(repo, publish)
        assert len(sent) == 3 and sent[0] == sent[2] != sent[1]

    asyncio.run(scenario())


def test_outbox_rollback() -> None:
    class BrokenRepo(MemoryRepository):
        async def enqueue(self, check: CheckRun) -> None:
            await super().enqueue(check)
            raise RuntimeError("Injected failure")

    async def scenario() -> None:
        repo = BrokenRepo()
        async with client(repo) as api:
            sid = await prepare(api)
        with pytest.raises(RuntimeError, match="Injected failure"):
            await ChecksService(repo).start_check(
                await DemoTokens(repo).validate("admin"), sid, CheckType.CODE, uuid4()
            )
        async with repo.transaction():
            assert not await repo.pending()
            assert not await repo.list_checks()
            submission = await repo.get_submission(sid)
            assert submission and submission.status == SubmissionStatus.SUBMITTED

    asyncio.run(scenario())


def test_demo_student_isolation() -> None:
    async def scenario() -> None:
        async with client(MemoryRepository()) as api:
            sid = await prepare(api)
            cid = (await api.get("courses")).json()["data"][0]["id"]
            other = DemoTokens.actors["student2"]
            api.headers["Authorization"] = "Bearer student2"
            assert (await api.get("courses")).json()["data"] == []
            roster = f"courses/{cid}/students/{other.id}"
            assert (await api.post(roster)).status_code == 403
            assert (
                await api.post(roster, headers={"Authorization": "Bearer admin"})
            ).status_code == 204
            assert (await api.get(f"courses/{cid}")).status_code == 200
            assert (await api.get("submissions")).json()["data"] == []
            assert (await api.get(f"submissions/{sid}")).status_code == 403

    asyncio.run(scenario())
