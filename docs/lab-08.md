# Лабораторная № 8. Безопасность, тестирование, Docker и CI

[Задание](study/lab-08.pdf) · [Compose](../docker-compose.yml) · [CI](../.github/workflows/ci.yml)

## Проверки

Нужны Python 3.15, uv, Docker с Compose v2 и доступ к Docker API. Для сквозного теста также нужны curl и openssl. Выполняйте команды в корне проекта.

```bash
uv sync --frozen
uv run --no-sync ruff check
uv run --no-sync ruff format --check
uv run --no-sync ty check
uv run --no-sync pytest -q tests/unit tests/integration --cov=course-service/src --cov-fail-under=80
docker build -t course-service/kim:20261219 .
sh scripts/e2e.sh
```

| Каталог | Что проверяется |
|---|---|
| [unit](../tests/unit/) | JWT, повторная проверка работы и отправка при HTTP 503. Docker не нужен. |
| [integration](../tests/integration/) | Права, курсы, задания, сдачи, оценки, вебхуки и лимиты. Testcontainers поднимает PostgreSQL и Redis на время прогона. Alembic применяет миграции к тестовой БД. |
| [e2e](../tests/e2e/) | Доступ к API и полный путь работы от создания курса до получения результата mock checker через Celery и подписанный вебхук. |

[Скрипт](../scripts/e2e.sh) использует отдельный проект Compose, случайный порт и временные секреты. После прогона он удаляет свои контейнеры и тома. Без E2E_URL обычный pytest пропускает сквозные тесты. Покрытие измеряется для course-service/src на модульных и интеграционных тестах.

## Запуск приложения

При первой установке скопируйте .env.example в .env и замените POSTGRES_PASSWORD на случайную hex-строку. Получить её можно командой `openssl rand -hex 32`. Для уже созданной базы сохраните действующий пароль.

В обычном режиме задайте JWT_SECRET длиной от 32 символов и оставьте DEMO_AUTH=false. Для локальной демонстрации включите DEMO_AUTH=true без JWT_SECRET. Чтобы подключить mock checker, задайте COMPOSE_PROFILES=mock, CHECK_QUEUE_URL=http://mock-checker:8001/checks и отдельный случайный WEBHOOK_SECRET.

```bash
docker compose up -d --build --wait
docker compose ps -a
docker compose exec -T course-service id
curl -fsS http://127.0.0.1:8000/service/
```

[Dockerfile](../Dockerfile) устанавливает зависимости в builder и переносит виртуальное окружение в образ course-service/kim:20261219. Процесс работает от nobody. [Фильтр контекста](../.dockerignore) исключает .env, тесты и локальные файлы.

Compose объединяет сервисы в сети проекта. С хоста доступен только [Course Service](http://127.0.0.1:8000/docs). Для подключения к PostgreSQL используйте `docker compose exec postgres psql -U course -d courses`, к Redis — `docker compose exec redis redis-cli`. Остановить сервисы с сохранением данных можно командой `docker compose down`.
