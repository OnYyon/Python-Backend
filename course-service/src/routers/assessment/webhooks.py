from typing import Annotated

from fastapi import APIRouter, Header, Request, Response

from src.infrastructure.auth.webhook import verify_webhook
from src.models import CheckResult
from src.routers.dependencies import ChecksDependency

router = APIRouter(prefix="/api/v1/webhooks", tags=["Webhooks"])


@router.post("/checks", status_code=204)
async def complete_check(
    request: Request,
    service: ChecksDependency,
    event: CheckResult,
    x_timestamp: Annotated[str, Header()],
    x_signature: Annotated[str, Header()],
) -> Response:
    request.state.check_id = event.check_id
    verify_webhook(
        request.app.state.settings,
        x_timestamp,
        x_signature,
        await request.body(),
    )

    await service.complete(event)
    request.state.stage = "webhook"
    if not event.passed:
        request.state.reason = "checker_reported_failure"
    request.state.outcome = "passed" if event.passed else "failed"
    return Response(status_code=204)
