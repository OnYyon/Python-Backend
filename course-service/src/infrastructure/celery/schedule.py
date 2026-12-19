from src.infrastructure.config import Settings


def beat_schedule(settings: Settings) -> dict[str, dict[str, object]]:
    schedule: dict[str, dict[str, object]] = {
        "cleanup-outbox": {
            "task": "course.cleanup_outbox",
            "schedule": float(settings.outbox_cleanup_interval),
        },
    }

    if settings.check_queue_url:
        schedule["dispatch-checks"] = {
            "task": "course.dispatch_checks",
            "schedule": settings.check_poll_interval,
            "options": {"expires": settings.check_poll_interval},
        }

    return schedule
