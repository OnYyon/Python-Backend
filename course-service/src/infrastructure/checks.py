import httpx2

from src.infrastructure.config import Settings
from src.infrastructure.http.resilience import CircuitBreaker, ReliableHttp
from src.models import CheckRun


class CheckPublisher:
    def __init__(
        self,
        client: httpx2.AsyncClient,
        settings: Settings,
        breaker: CircuitBreaker | None = None,
    ) -> None:
        if settings.check_queue_url is None:
            raise ValueError("CHECK_QUEUE_URL is required")

        self.url = str(settings.check_queue_url)
        self.http = ReliableHttp(client, settings, breaker)

    async def publish(self, run: CheckRun) -> None:
        request = httpx2.Request(
            "POST",
            self.url,
            json=run.model_dump(mode="json", exclude_none=True),
            headers={"Idempotency-Key": str(run.id)},
        )
        await self.http.send(request)
