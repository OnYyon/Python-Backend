"""One parameterized error for domain rules, integrations and HTTP responses."""

from dataclasses import asdict, dataclass
from http import HTTPStatus


@dataclass
class ServiceError(Exception):
    status: int
    code: str
    detail: str
    type: str = "about:blank"
    title: str = ""
    instance: str = ""
    request_id: str = ""
    retry_after: int | None = None
    log_reason: str = ""

    def __post_init__(self) -> None:
        if not self.title:
            self.title = HTTPStatus(self.status).phrase
        Exception.__init__(self, self.detail)

    def to_dict(self, *, instance: str, request_id: str) -> dict[str, object]:
        """Serialize the common contract with context from the current request."""
        fields = asdict(self)
        fields.pop("retry_after")
        fields.pop("log_reason")
        return {**fields, "instance": instance, "request_id": request_id}
