from fastapi import APIRouter

from src.models import ServiceInfo

router = APIRouter(prefix="/service", tags=["service"])


@router.get(
    "/",
    response_model=ServiceInfo
)
async def info() -> ServiceInfo:
    raise NotImplementedError("Course Service is a scaffold")
