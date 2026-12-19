"""Interfaces for external integrations; no concrete adapters."""

from typing import Protocol
from uuid import UUID

from src.models import Actor, Assignment


class TokenValidator(Protocol):
    """Validate a bearer token through an identity provider and return its actor.

    A future Keycloak adapter implements this interface; routers and services
    remain independent of the provider and of the token format.
    """

    async def validate(self, token: str) -> Actor: ...


class AssignmentCachePort(Protocol):
    async def lookup(
        self,
        assignment_id: UUID,
    ) -> tuple[Assignment | None, str | None]: ...

    async def store(self, item: Assignment, token: str) -> None: ...

    async def invalidate(self, assignment_id: UUID) -> None: ...
