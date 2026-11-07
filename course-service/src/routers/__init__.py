from fastapi import APIRouter

from src.routers.assignments import router as assignments_router
from src.routers.checks import router as checks_router
from src.routers.courses import router as courses_router
from src.routers.enrollments import router as enrollments_router
from src.routers.grades import router as grades_router
from src.routers.health import router as health_router
from src.routers.submissions import router as submissions_router

router = APIRouter()
router.include_router(courses_router)
router.include_router(enrollments_router)
router.include_router(assignments_router)
router.include_router(submissions_router)
router.include_router(checks_router)
router.include_router(grades_router)
router.include_router(health_router)
