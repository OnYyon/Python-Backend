FROM python:3.15-slim AS builder

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv pip install --no-cache-dir uv==0.14.0 && uv sync --python /usr/local/bin/python --no-python-downloads --frozen --no-dev --no-install-project
FROM python:3.15-slim
WORKDIR /app
COPY --from=builder /app/.venv ./.venv
COPY alembic.ini ./
COPY migrations/ ./migrations/
COPY scripts/lab05.py ./scripts/lab05.py
COPY docs/openapi.yml ./docs/openapi.yml
COPY course-service/src/ ./course-service/src/
COPY mock_checker/ ./mock_checker/
ENV PYTHONPATH=/app/course-service
USER nobody
EXPOSE 8000
CMD [".venv/bin/uvicorn", "src.main:app", "--no-proxy-headers", "--app-dir", "course-service", "--host", "0.0.0.0", "--port", "8000"]
