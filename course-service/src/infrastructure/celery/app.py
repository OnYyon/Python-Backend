from celery import Celery
from kombu.entity import Queue

from src.infrastructure.celery.schedule import beat_schedule
from src.infrastructure.config import get_settings

settings = get_settings()
broker = settings.celery_broker_url

app = Celery(
    "course_service",
    broker=broker.get_secret_value() if broker else "memory://",
    include=[
        "src.infrastructure.celery.checks",
        "src.infrastructure.celery.maintenance",
    ],
)

app.conf.update(
    task_always_eager=broker is None,
    task_ignore_result=True,
    task_default_queue="course.maintenance",
    task_queues=(Queue("course.maintenance"), Queue(settings.check_task_queue)),
    task_routes={"course.send_check": {"queue": settings.check_task_queue}},
    worker_disable_prefetch=True,
    worker_prefetch_multiplier=1,
    beat_schedule=beat_schedule(settings),
)
