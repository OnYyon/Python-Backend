from fastapi import APIRouter

from src.models import ServiceInfo

router = APIRouter(prefix="/service", tags=["service"])


@router.get(
    "/",
    response_model=ServiceInfo,
    responses={429: {"$ref": "#/components/responses/RateLimited"}},
)
async def info() -> ServiceInfo:
    return ServiceInfo()
