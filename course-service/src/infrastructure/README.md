# Infrastructure

## Overview

This package loads settings, correlates HTTP requests and defines the integration interfaces.

## Interface

- `get_settings()` returns application metadata in `Settings.app`. [config.py:get_settings] [config.py:AppSettings]
- `CorrelationMiddleware` wraps an ASGI app. `problem()` converts a service error into an HTTP response. [http/middleware.py:CorrelationMiddleware] [http/middleware.py:problem]
- The async protocols declare token validation and submission checks. [ports.py:TokenValidator] [ports.py:Checker]

## Invariants

- Non-HTTP scopes pass through. HTTP requests use a normalized UUID from `X-Request-ID` or a new UUID4. [http/middleware.py:CorrelationMiddleware.__call__]
- Problem responses include the request path and ID, use `application/problem+json` and add a Bearer challenge for 401. [http/middleware.py:problem]

## Side Effects

- Settings read environment variables and a UTF-8 `.env` file with `__` for nested keys. The getter caches the result. [config.py:Settings] [config.py:get_settings]
- Middleware sets the response ID header and restores the previous context on exit. It logs unhandled exceptions, sends a 500 if the response has yet to start and re-raises otherwise. [http/middleware.py:CorrelationMiddleware.__call__]

## Verification

Run `pytest` from the repository root.
