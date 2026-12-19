FROM python:3.14-slim

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv && uv sync --frozen --no-dev --no-install-project
COPY alembic.ini ./
COPY migrations/ ./migrations/
COPY scripts/lab05.py ./scripts/lab05.py
COPY docs/openapi.yml ./docs/openapi.yml
COPY course-service/src/ ./course-service/src/
EXPOSE 8000
CMD [".venv/bin/uvicorn", "src.main:app", "--app-dir", "course-service", "--host", "0.0.0.0", "--port", "8000"]
