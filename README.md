# Course Service

## Запуск

Нужны Docker и Docker Compose. При первом запуске скопируйте `.env.example` в `.env`. Задайте `POSTGRES_PASSWORD` и `WEBHOOK_SECRET` разными значениями из двух запусков `openssl rand -hex 32`. Для локальной проверки оставьте `JWT_SECRET` пустым и включите в `.env` три настройки.

```dotenv
DEMO_AUTH=true
COMPOSE_PROFILES=mock
CHECK_QUEUE_URL=http://mock-checker:8001/checks
```

```bash
docker compose up -d --build --wait
docker compose exec -T cource-service .venv/bin/python scripts/lab05.py seed
```

Первая команда запускает сервисы и применяет миграции Alembic. Вторая загружает демоданные.

[Swagger UI](http://127.0.0.1:8000/docs) · [Проверка доступности](http://127.0.0.1:8000/service/)

## Тестовые токены

В Swagger нажмите **Authorize** и введите токен без префикса `Bearer`. В HTTP-запросе используйте заголовок `Authorization: Bearer admin`.

| Токен | Роль |
|---|---|
| `admin` | Администратор |
| `professor` | Преподаватель |
| `student` | Студент |
| `student2` | Второй студент для проверки разграничения доступа |

## Схема проекта

```mermaid
flowchart LR
    Client[Клиент] -->|HTTP| API[Course Service]
    API --> DB[(PostgreSQL)]
    API --> Cache[(Redis · кэш)]
    Alembic --> DB
    Beat[Celery Beat] --> Broker[(Redis · очередь)]
    Broker --> Worker[Celery Worker]
    Worker --> DB
    Worker -->|Задание| Mock[Mock Checker]
    Mock -->|Результат проверки| API
```

[Схема базы данных](docs/course-service-er.svg)
