from uuid import UUID

import jwt
from pydantic import SecretStr

from src.models import Actor, Role
from src.models.errors import ServiceError


class JwtValidator:
    def __init__(
        self,
        secret: SecretStr,
        issuer: str,
        audience: str,
    ) -> None:
        self.secret = secret
        self.issuer = issuer
        self.audience = audience

    async def validate(self, token: str) -> Actor:
        try:
            claims = jwt.decode(
                token,
                self.secret.get_secret_value(),
                algorithms=["HS256"],
                issuer=self.issuer,
                audience=self.audience,
                options={"require": ["sub", "role", "course_ids", "exp", "iss", "aud"]},
            )

            if not isinstance(claims["sub"], str):
                raise ValueError("Invalid subject")

            grants = claims["course_ids"]
            if not isinstance(grants, list):
                raise ValueError("Invalid course_ids")
            if not all(isinstance(uid, str) for uid in grants):
                raise ValueError("Invalid course_ids")

            return Actor(
                UUID(claims["sub"]),
                Role(claims["role"]),
                frozenset(UUID(uid) for uid in grants),
            )
        except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError) as exc:
            raise ServiceError(
                401,
                "TOKEN_INVALID",
                "Invalid or expired token",
                log_reason=type(exc).__name__
                if isinstance(exc, jwt.InvalidTokenError)
                else "invalid_claims",
            ) from exc
