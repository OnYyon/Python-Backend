from fastapi import APIRouter

from src.routers.assessment.checks import router as checks_router
from src.routers.assessment.grades import router as grades_router
from src.routers.assessment.submissions import router as submissions_router
from src.routers.assessment.webhooks import router as webhooks_router
from src.routers.health import router as health_router
from src.routers.teaching.assignments import router as assignments_router
from src.routers.teaching.courses import router as courses_router
from src.routers.teaching.enrollments import router as enrollments_router

router = APIRouter()
router.include_router(courses_router)
router.include_router(enrollments_router)
router.include_router(assignments_router)
router.include_router(submissions_router)
router.include_router(checks_router)
router.include_router(grades_router)
router.include_router(health_router)
router.include_router(webhooks_router)
