#!/bin/sh
set -eu
workdir=$(mktemp -d)
export COMPOSE_PROJECT_NAME="lab08-e2e-$$"
export COMPOSE_FILE="$workdir/docker-compose.yml"
export COMPOSE_ENV_FILES="$workdir/.env"
sed -e 's/127.0.0.1:8000:8000/127.0.0.1:0:8000/' \
    -e "s|context: \.$|context: $PWD|" \
    docker-compose.yml > "$COMPOSE_FILE"
sed "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$(openssl rand -hex 24)/" .env.example > "$workdir/.env"
cat >> "$workdir/.env" <<EOF
DEMO_AUTH=true
CHECK_QUEUE_URL=http://mock-checker:8001/checks
CHECK_POLL_INTERVAL=1
MOCK_CHECKER_DELAY=1
WEBHOOK_SECRET=$(openssl rand -hex 32)
EOF
export COMPOSE_PROFILES=mock
trap 'docker compose down -v; rm -f "$COMPOSE_FILE" "$workdir/.env"; rmdir "$workdir"' EXIT
docker compose up -d --build --wait --wait-timeout 90
docker compose run --rm --no-deps migrate .venv/bin/alembic check
export E2E_URL="http://$(docker compose port cource-service 8000)"
curl -fsS "$E2E_URL/service/"
uv run --frozen pytest -q tests/e2e
