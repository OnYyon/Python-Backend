"""Interfaces for external integrations; no concrete adapters."""

from typing import Protocol

from src.models import Actor, CheckResult, CheckType, Submission


class TokenValidator(Protocol):
    """Validate a bearer token through an identity provider and return its actor.

    A future Keycloak adapter implements this interface; routers and services
    remain independent of the provider and of the token format.
    """

    async def validate(self, token: str) -> Actor: ...


class Checker(Protocol):
    async def check(self, submission: Submission, kind: CheckType) -> CheckResult: ...
