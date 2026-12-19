#!/bin/sh
set -eu
export COMPOSE_PROJECT_NAME="lab08-e2e-$$"
export COMPOSE_ENV_FILES=.env.example COURSE_ENV_FILE=.env.example COMPOSE_PROFILES=mock DEMO_AUTH=true JWT_SECRET=""
export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
export WEBHOOK_SECRET="$(openssl rand -hex 32)"
export CHECK_QUEUE_URL=http://mock-checker:8001/checks
export CHECK_POLL_INTERVAL=1 MOCK_CHECKER_DELAY=1 MOCK_CHECKER_FAIL=false API_PORT=0
trap 'docker compose down -v' EXIT
docker compose up -d --wait --wait-timeout 90
export E2E_URL="http://$(docker compose port course-service 8000)"
curl -fsS "$E2E_URL/service/"
uv run --frozen pytest -q tests/e2e
