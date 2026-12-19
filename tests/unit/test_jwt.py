from secrets import token_hex
from time import time
from uuid import uuid4

import jwt
import pytest
from pydantic import SecretStr
from src.infrastructure.auth.jwt import JwtValidator
from src.models import Actor, Role
from src.models.errors import ServiceError


@pytest.fixture
def claims() -> dict[str, object]:
    return {
        "sub": str(uuid4()),
        "role": "STUDENT",
        "course_ids": [str(uuid4())],
        "iss": "identity",
        "aud": "course",
        "exp": int(time()) + 60,
    }


async def test_grants(claims: dict[str, object]) -> None:
    secret = token_hex(32)
    user, course = uuid4(), uuid4()
    claims.update(sub=str(user), course_ids=[str(course)])
    validator = JwtValidator(SecretStr(secret), "identity", "course")
    actor = await validator.validate(jwt.encode(claims, secret))
    assert actor == Actor(user, Role.STUDENT, frozenset({course}))


@pytest.mark.parametrize(
    "changes",
    [
        {"exp": 1},
        {"role": "ROOT"},
        {"aud": "other"},
        {"iss": "other"},
        {"course_ids": "all"},
        {"course_ids": [123]},
        {"sub": "bad"},
    ],
)
async def test_invalid_claims(claims: dict[str, object], changes: dict[str, object]) -> None:
    secret = token_hex(32)
    validator = JwtValidator(SecretStr(secret), "identity", "course")
    with pytest.raises(ServiceError) as error:
        await validator.validate(jwt.encode(claims | changes, secret))
    assert error.value.status == 401


async def test_wrong_signature(claims: dict[str, object]) -> None:
    validator = JwtValidator(SecretStr(token_hex(32)), "identity", "course")
    with pytest.raises(ServiceError):
        await validator.validate(jwt.encode(claims, token_hex(32)))
