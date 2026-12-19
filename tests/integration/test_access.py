from secrets import token_hex
from time import time
from uuid import uuid4

import jwt
from httpx2 import ASGITransport, AsyncClient
from pydantic import SecretStr
from src.app import create_app
from src.infrastructure.config import Settings


async def test_professor_needs_course_grant(settings: Settings) -> None:
    secret = token_hex(32)
    settings = settings.model_copy(update={"demo_auth": False, "jwt_secret": SecretStr(secret)})
    app = create_app(settings)
    professor = str(uuid4())
    claims = {
        "sub": str(uuid4()),
        "role": "ADMIN",
        "course_ids": [],
        "exp": int(time()) + 300,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
    }
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test/api/v1/") as api,
    ):
        api.headers["Authorization"] = "Bearer admin"
        assert (await api.get("courses")).status_code == 401
        api.headers["Authorization"] = "Bearer " + jwt.encode(claims, secret)
        created = await api.post(
            "courses",
            headers={"Idempotency-Key": str(uuid4())},
            json={"title": "Access", "description": "JWT", "professor_id": professor},
        )
        assert created.status_code == 201
        course = created.json()["id"]
        path = "courses/" + course
        claims.update(sub=professor, role="PROFESSOR")
        api.headers["Authorization"] = "Bearer " + jwt.encode(claims, secret)
        assert (await api.get(path)).status_code == 404
        claims["course_ids"] = [course]
        api.headers["Authorization"] = "Bearer " + jwt.encode(claims, secret)
        assert (await api.get(path)).status_code == 200
        assert (await api.patch(path, json={"professor_id": str(uuid4())})).status_code == 403
