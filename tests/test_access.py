import asyncio
from datetime import UTC, datetime, timedelta
from time import time
from uuid import UUID, uuid4

import jwt
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr
from src.app import create_app
from src.infrastructure.config import Settings
from src.infrastructure.memory import MemoryRepository


def test_signed_course_access() -> None:
    secret = uuid4().hex + uuid4().hex
    config = Settings(demo_auth=False, jwt_secret=SecretStr(secret))
    admin, professor, student, other = (uuid4() for _ in range(4))

    def auth(uid: UUID, role: str, *courses: str) -> dict[str, str]:
        token = jwt.encode(
            {
                "sub": str(uid),
                "role": role,
                "course_ids": list(courses),
                "iss": config.jwt_issuer,
                "aud": config.jwt_audience,
                "exp": int(time()) + 600,
            },
            secret,
            algorithm="HS256",
        )
        return {"Authorization": f"Bearer {token}", "Idempotency-Key": str(uuid4())}

    async def scenario() -> None:
        repo = MemoryRepository()
        app = create_app(config, repository=repo)
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test/api/v1/"
        ) as api:
            payload = {"title": "Lab", "description": "Example", "professor_id": str(professor)}
            ids = []
            for _ in range(2):
                response = await api.post("courses", headers=auth(admin, "ADMIN"), json=payload)
                assert response.status_code == 201
                ids.append(response.json()["id"])
            cid, other_cid = ids
            course = f"courses/{cid}"
            roster = course + "/students"
            admin_access = auth(admin, "ADMIN", cid)
            denied = auth(admin, "ADMIN", other_cid)
            assert (await api.get("courses", headers=auth(admin, "ADMIN"))).json()["pagination"][
                "total"
            ] == 0
            assert (await api.get(course, headers=denied)).status_code == 404
            assert (
                await api.patch(course, headers=denied, json={"title": "Bad"})
            ).status_code == 403
            assert (await api.delete(course, headers=denied)).status_code == 403
            assert (await api.post(f"{roster}/{student}", headers=denied)).status_code == 403
            assert (
                await api.patch(course, headers=admin_access, json={"status": "PUBLISHED"})
            ).status_code == 200
            learner = auth(student, "STUDENT", cid)
            assert (await api.get(course, headers=learner)).status_code == 404
            for uid in (student, other):
                assert (await api.post(f"{roster}/{uid}", headers=admin_access)).status_code == 204
            assert (await api.get(roster, headers=learner)).status_code == 403
            assert (await api.get(course, headers=learner)).status_code == 200
            assert (
                await api.get(course, headers=auth(student, "STUDENT", other_cid))
            ).status_code == 404
            teacher = auth(professor, "PROFESSOR", cid)
            assert (await api.get(roster, headers=teacher)).json()["data"] == [
                {"id": str(student)},
                {"id": str(other)},
            ]
            assert (await api.get(f"students/{student}", headers=admin_access)).status_code == 404
            now = datetime.now(UTC)
            task = {
                "course_id": cid,
                "title": "Test",
                "description": "Test",
                "attempts_limit": 3,
                "starts_at": (now - timedelta(hours=1)).isoformat(),
                "ends_at": (now + timedelta(hours=1)).isoformat(),
            }
            for invalid in [
                learner,
                auth(other, "PROFESSOR", cid),
                auth(professor, "PROFESSOR", other_cid),
            ]:
                assert (
                    await api.post("assignments", headers=invalid, json=task)
                ).status_code == 403
            aid = (await api.post("assignments", headers=teacher, json=task)).json()["id"]
            assert (await api.get(f"assignments/{aid}", headers=denied)).status_code == 404
            assert (await api.get("assignments", headers=denied)).json()["data"] == []
            data = {
                "assignment_id": aid,
                "source_url": "https://example.test/repo",
                "source_revision": "v1",
            }
            sid = (await api.post("submissions", headers=learner, json=data)).json()["id"]
            path = f"submissions/{sid}"
            assert (
                await api.put(path + "/grade", headers=teacher, json={"value": 90})
            ).status_code == 200
            for invalid in [
                denied,
                auth(other, "STUDENT", cid),
                auth(professor, "PROFESSOR"),
                auth(student, "STUDENT", other_cid),
            ]:
                assert (await api.get("submissions", headers=invalid)).json()["pagination"][
                    "total"
                ] == 0
                for suffix in ("", "/checks", "/grade"):
                    assert (await api.get(path + suffix, headers=invalid)).status_code == 403
                assert (await api.post(path + "/checks/code", headers=invalid)).status_code == 403
                assert (
                    await api.put(path + "/grade", headers=invalid, json={"value": 0})
                ).status_code == 403
            assert (await api.get(path + "/grade", headers=learner)).json()["value"] == 90
            async with repo.transaction():
                assert not await repo.pending()
            assert (await api.post(path + "/checks/code", headers=teacher)).status_code == 202
            assert (
                await api.patch(course, headers=admin_access, json={"professor_id": str(uuid4())})
            ).status_code == 200
            assert (await api.post(path + "/checks/code", headers=teacher)).status_code == 403
            assert (
                await api.delete(f"{roster}/{student}", headers=admin_access)
            ).status_code == 204
            assert (await api.post("submissions", headers=learner, json=data)).status_code == 403
            assert (await api.get(path + "/grade", headers=learner)).status_code == 403
            assert (await api.get("courses", headers=learner)).json()["data"] == []

    asyncio.run(scenario())
