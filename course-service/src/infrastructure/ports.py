"""Interfaces for external integrations; no concrete adapters."""

from typing import Protocol
from uuid import UUID

from src.models import Actor, CheckResult, CheckType, Student, Submission


class TokenValidator(Protocol):
    """Validate a bearer token through an identity provider and return its actor.

    A future Keycloak adapter implements this interface; routers and services
    remain independent of the provider and of the token format.
    """

    async def validate(self, token: str) -> Actor: ...


class StudentDirectory(Protocol):
    async def get_student(self, student_id: UUID) -> Student: ...


class Checker(Protocol):
    async def check(self, submission: Submission, kind: CheckType) -> CheckResult: ...
