# FastAPI application

## Overview

`src.main:app` exposes the ASGI application. Use the factory to supply settings or select routers. [main.py:app] [app.py:create_app]

## Interface

- `create_app(settings=None, routers=None, *, repository=None, validator=None)` returns a FastAPI instance with API version `1.2.0`. [app.py:create_app]
- [Routers](./routers/README.md) declare the HTTP API and dependencies.
- [Models](./models/README.md) define payloads, actor identity and errors.
- [Services](./services/README.md) specify async business operations.
- [Repository](./repository/README.md) defines persistence and transaction requirements.
- [Infrastructure](./infrastructure/README.md) supplies settings, request correlation and external integration protocols.

## Invariants

- Omitting routers selects the aggregate router. Passing an empty sequence includes no application routes. [app.py:create_app]
- Request validation failures become 400 `BAD_REQUEST`. [app.py:validation_error]
- HTTP exceptions retain their status with code `HTTP_ERROR`. Service errors pass directly to the problem response builder. [app.py:http_error] [app.py:service_error]

## Side Effects

- Importing `src.main` creates the app, installs correlation middleware and registers three exception handlers and the selected routers. [main.py:app] [app.py:create_app]

## Verification

Run `pytest` from the repository root.


## Navigation

| Area | HTTP routes | Business logic | Schemas |
| --- | --- | --- | --- |
| Courses, enrollment and assignments | [teaching](routers/teaching/) | [teaching](services/teaching/) | [teaching](models/teaching/) |
| Submissions, checks and grades | [assessment](routers/assessment/) | [assessment](services/assessment/) | [assessment](models/assessment/) |

Shared access rules live in [services/access.py](services/access.py). The [repository](repository/) contains the contract, in-memory implementation and [SQLAlchemy implementation](repository/database/). Infrastructure handles [authentication](infrastructure/auth/) and [HTTP middleware and OpenAPI](infrastructure/http/).
