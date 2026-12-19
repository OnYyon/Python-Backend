FROM python:3.15-slim AS builder

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv pip install --no-cache-dir uv==0.14.0 && uv sync --python /usr/local/bin/python --no-python-downloads --frozen --no-dev --no-install-project

FROM python:3.15-slim AS runtime
WORKDIR /app
COPY --from=builder /app/.venv ./.venv
ENV PYTHONPATH=/app/course-service
USER nobody

FROM runtime AS mock-checker
COPY mock_checker/ ./mock_checker/
EXPOSE 8001
CMD [".venv/bin/uvicorn", "mock_checker.app:application", "--factory", "--host", "0.0.0.0", "--port", "8001", "--no-proxy-headers"]

FROM runtime AS configured
COPY course-service/src/infrastructure/config.py ./course-service/src/infrastructure/

FROM configured AS migrate
COPY alembic.ini ./
COPY migrations/ ./migrations/
COPY course-service/src/repository/database/models.py ./course-service/src/repository/database/
CMD [".venv/bin/alembic", "upgrade", "head"]

FROM configured AS tasks
COPY course-service/src/infrastructure/celery/ ./course-service/src/infrastructure/celery/
COPY course-service/src/infrastructure/checks.py ./course-service/src/infrastructure/
COPY course-service/src/infrastructure/http/resilience.py ./course-service/src/infrastructure/http/
COPY course-service/src/models/ ./course-service/src/models/
COPY course-service/src/repository/ ./course-service/src/repository/
COPY course-service/src/services/assessment/outbox.py ./course-service/src/services/assessment/

FROM tasks AS task-worker
CMD [".venv/bin/celery", "-A", "src.infrastructure.celery.app", "worker", "--concurrency=1", "--loglevel=INFO"]

FROM tasks AS task-scheduler
CMD [".venv/bin/celery", "-A", "src.infrastructure.celery.app", "beat", "--schedule=/tmp/course-beat", "--loglevel=INFO"]

FROM runtime AS course-service
COPY scripts/lab05.py ./scripts/lab05.py
COPY docs/openapi.yml ./docs/openapi.yml
COPY --exclude=infrastructure/celery course-service/src/ ./course-service/src/
EXPOSE 8000
CMD [".venv/bin/uvicorn", "src.main:app", "--no-access-log", "--no-proxy-headers", "--app-dir", "course-service", "--host", "0.0.0.0", "--port", "8000"]
