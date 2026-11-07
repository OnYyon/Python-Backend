"""One parameterized error for domain rules, integrations and HTTP responses."""

from dataclasses import asdict, dataclass
from http import HTTPStatus


@dataclass
class ServiceError(Exception):
    """Raise with the required fields; the HTTP boundary adds request context.

    Example: raise ServiceError(status=409, code="COURSE_IN_USE", detail="Course is in use")
    No separate exception subclasses are needed for individual error cases.
    """

    status: int
    code: str
    detail: str
    type: str = "about:blank"
    title: str = ""
    instance: str = ""
    request_id: str = ""

    def __post_init__(self) -> None:
        if not self.title:
            self.title = HTTPStatus(self.status).phrase
        Exception.__init__(self, self.detail)

    def to_dict(self, *, instance: str, request_id: str) -> dict[str, object]:
        """Serialize the common contract with context from the current request."""
        return {**asdict(self), "instance": instance, "request_id": request_id}
