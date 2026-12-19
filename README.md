# PythonLab — Course Service

[Лабораторная № 2 — проектирование REST API](./docs/lab-02.md) · [OpenAPI](./docs/openapi.yml)

## System Overview

This Python 3.14+ project defines a FastAPI scaffold for courses, enrollment, assignments, submissions, checks and grades. The default application exposes the API schema. Its business handlers and service information endpoint still raise `NotImplementedError`, which the app maps to HTTP 501. [pyproject.toml:project] [course-service/src/routers/health.py:info] [course-service/src/app.py:not_implemented]

## Subdirectories & System Boundaries

- [Course Service](./course-service/README.md) contains the ASGI application and the contracts for business operations, storage and external integrations.
- The [route table](./course-service/src/routers/README.md) lists the declared methods and paths. The [application guide](./course-service/src/README.md) explains how to supply routers and how exceptions become responses.

## Global Invariants

- HTTP requests receive a UUID correlation ID. Problem responses include that ID and the request path. [course-service/src/infrastructure/middleware.py:CorrelationMiddleware] [course-service/src/infrastructure/middleware.py:problem]
- Storage adapters must return detached values, serialize transactions and roll back failed or cancelled transactions. [course-service/src/repository/contract.py:CourseRepository]

## Global Side Effects

- Importing `src.main` builds the default app and loads cached settings from the environment and optional `.env` file. [course-service/src/main.py:app] [course-service/src/infrastructure/config.py:get_settings] [course-service/src/infrastructure/config.py:Settings]
- Middleware writes `X-Request-ID` on HTTP responses and logs unhandled exceptions. [course-service/src/infrastructure/middleware.py:CorrelationMiddleware]

## System Verification

Run `pytest` from the repository root. The test configuration adds `course-service` to the Python path and discovers tests under `tests/`. [pyproject.toml:tool.pytest.ini_options]
