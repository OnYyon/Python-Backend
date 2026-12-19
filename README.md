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

В [Swagger](http://127.0.0.1:8000/docs) нажмите **Authorize**, введите токен без `Bearer` и подтвердите вход. Чтобы сменить роль, выберите **Authorize → Logout** и введите другой токен. В curl или Postman передавайте заголовок `Authorization: Bearer admin`, подставив нужный токен.

| Токен | UUID | Что можно проверить |
|---|---|---|
| `admin` | `00000000-0000-0000-0000-000000000001` | Создание и публикация курса, зачисление |
| `professor` | `00000000-0000-0000-0000-000000000002` | Задания, проверки и оценки на своих курсах |
| `student` | `00000000-0000-0000-0000-000000000003` | Сдача решений, просмотр своих результатов |
| `student2` | `00000000-0000-0000-0000-000000000004` | Проверка доступа без зачисления |

## Как вызвать ручки в Swagger

Откройте ссылку на операцию в таблице, нажмите **Try it out**, заполните параметры и нажмите **Execute**. В поле **Request body** замените пример целиком. В таблицах опущен префикс `/api/v1`, кроме отдельного маршрута `/service/`.

### Данные после seed

Идентификаторы относятся к одному курсу **Python 01**. Их можно сразу копировать в Swagger. Повторный запуск `seed` пропускает существующие курсы и не продлевает срок заданий.

| Поле | Значение |
|---|---|
| `course_id` | `a8b9df12-e1b2-5248-addd-eb0314506de1` |
| `professor_id` | `00000000-0000-0000-0000-000000000002` |
| `student_id` | `00000000-0000-0000-0000-000000000003` |
| `assignment_id` | `3f5f2adc-02e2-5bcf-af2b-ab59ce363583` |
| `submission_id` | `2aca04be-6b54-5bc0-9bba-79e5f1a4d9ad` |
| `check_id` | `320be28b-8635-5002-83ab-301c38f76c4b` |

### Чтение без изменения данных

Начните с токена `student` и запроса оценки по `submission_id`. В исходном наборе оценка равна **95**. Под `student2` запрос той же сдачи вернёт `403`.

Все запросы ниже возвращают `200` при указанной роли и исходных демоданных. В списках можно оставить `offset=0` и `limit=10`. Допустимы `offset ≥ 0` и `limit` от 1 до 100. Фильтры необязательны.

| Операция | Токен для примера | Параметры |
|---|---|---|
| [`GET /service/`](http://127.0.0.1:8000/docs#/service/info_service__get) | Без токена | Нет. Ожидается `{"healthy":true}` |
| [`GET /courses`](http://127.0.0.1:8000/docs#/Courses/courses_api_v1_courses_get) | `student` | `sort=title:asc`, `status=PUBLISHED`, `professor_id` |
| [`GET /courses/{course_id}`](http://127.0.0.1:8000/docs#/Courses/course_api_v1_courses__course_id__get) | `student` | `course_id` |
| [`GET /courses/{course_id}/students`](http://127.0.0.1:8000/docs#/Enrollments/students_api_v1_courses__course_id__students_get) | `professor` | `course_id` |
| [`GET /assignments`](http://127.0.0.1:8000/docs#/Assignments/assignments_api_v1_assignments_get) | `student` | `course_id` |
| [`GET /assignments/{assignment_id}`](http://127.0.0.1:8000/docs#/Assignments/assignment_api_v1_assignments__assignment_id__get) | `student` | `assignment_id` |
| [`GET /submissions`](http://127.0.0.1:8000/docs#/Submissions/submissions_api_v1_submissions_get) | `professor` | `assignment_id`, `student_id`, `status=CHECKED` |
| [`GET /submissions/{submission_id}`](http://127.0.0.1:8000/docs#/Submissions/submission_api_v1_submissions__submission_id__get) | `student` | `submission_id` |
| [`GET /submissions/{submission_id}/checks`](http://127.0.0.1:8000/docs#/Submissions/checks_api_v1_submissions__submission_id__checks_get) | `student` | `submission_id` |
| [`GET /submissions/{submission_id}/grade`](http://127.0.0.1:8000/docs#/Submissions/grade_api_v1_submissions__submission_id__grade_get) | `student` | `submission_id` |

Статусы курсов — `DRAFT`, `PUBLISHED`, `COMPLETED`, `ARCHIVED`. Сортировка по умолчанию — `created_at:desc`. Статусы сдач — `SUBMITTED`, `CHECKING`, `CHECKED`, `FAILED`.

### Запросы, которые меняют данные

Ниже можно пройти весь сценарий на **новом курсе**. В полях пути вводите UUID без фигурных скобок. В JSON заменяйте `COURSE_ID` и `ASSIGNMENT_ID` на поле `id` из соответствующего ответа. При запуске проверки нужен ID **сдачи**, а не задания.

Для пяти операций нужен заголовок **Idempotency-Key**. В Swagger он отображается отдельным полем. Для первого прогона подойдут ключи из таблицы.

| Действие | Idempotency-Key |
|---|---|
| Создать курс | `11111111-1111-4111-8111-111111111111` |
| Создать задание | `22222222-2222-4222-8222-222222222222` |
| Отправить решение | `33333333-3333-4333-8333-333333333333` |
| Проверить код | `44444444-4444-4444-8444-444444444444` |
| Проверить сходство | `55555555-5555-4555-8555-555555555555` |

Для новой операции сгенерируйте свежий ключ командой `python3 -c "import uuid; print(uuid.uuid4())"`. Повтор той же операции от того же пользователя с тем же ключом и данными вернёт сохранённый ответ. Если изменить данные и оставить ключ, получите `409 KEY_REUSED`.

### 1. Курс и зачисление

Войдите под `admin`. Выполните запросы сверху вниз. После создания сохраните `id` как `course_id`. Для зачисления используйте UUID пользователя `student` из таблицы токенов.

| Операция | Что передать | Ответ |
|---|---|---|
| [`POST /courses`](http://127.0.0.1:8000/docs#/Courses/create_course_api_v1_courses_post) | Ключ создания курса и JSON ниже | `201`, курс в статусе `DRAFT` |
| [`PATCH /courses/{course_id}`](http://127.0.0.1:8000/docs#/Courses/patch_course_api_v1_courses__course_id__patch) | `course_id` и `{"status":"PUBLISHED"}` | `200`, курс опубликован |
| [`PUT /courses/{course_id}`](http://127.0.0.1:8000/docs#/Courses/put_course_api_v1_courses__course_id__put) | `course_id` и полный JSON ниже | `200`, курс обновлён |
| [`POST /courses/{course_id}/students/{student_id}`](http://127.0.0.1:8000/docs#/Enrollments/enroll_api_v1_courses__course_id__students__student_id__post) | Оба UUID в пути, без тела | `204`, студент зачислен |

**POST** — создание курса

```json
{
  "title": "Python Backend",
  "description": "Практика по REST API",
  "professor_id": "00000000-0000-0000-0000-000000000002"
}
```

**PUT** — замена всех изменяемых полей

```json
{
  "title": "Python Backend",
  "description": "Практика по FastAPI",
  "professor_id": "00000000-0000-0000-0000-000000000002",
  "status": "PUBLISHED"
}
```

Для **PATCH** достаточно одного поля. Преподаватель своего курса может менять только `title` и `description`. Повторное зачисление одного студента вернёт `409`.

### 2. Задание

Войдите под `professor`. Скопируйте обе даты из нужной строки в тело запроса Swagger. Время указано по Москве (`+03:00`).

| Сценарий | Начало `starts_at` | Конец `ends_at` |
|---|---|---|
| Сразу отправить решение, пропустить PATCH | `2026-01-01T00:00:00+03:00` | `2031-01-01T00:00:00+03:00` |
| Сначала проверить редактирование или удаление | `2030-01-01T00:00:00+03:00` | `2031-01-01T00:00:00+03:00` |

Пример POST ниже создаёт задание с будущим началом. Пример PATCH открывает приём решений. В момент `ends_at` приём уже закрыт.

| Операция | Что передать | Ответ |
|---|---|---|
| [`POST /assignments`](http://127.0.0.1:8000/docs#/Assignments/create_assignment_api_v1_assignments_post) | Ключ создания задания и JSON ниже | `201`, сохраните `id` как `assignment_id` |
| [`PATCH /assignments/{assignment_id}`](http://127.0.0.1:8000/docs#/Assignments/patch_assignment_api_v1_assignments__assignment_id__patch) | `assignment_id` и JSON ниже | `200`, приём решений открыт |

**POST** — замените `COURSE_ID`. Лимит попыток от 3 до 10. Поле `material_url` необязательно.

```json
{
  "course_id": "COURSE_ID",
  "title": "Лабораторная работа 8",
  "description": "Отправьте ссылку на репозиторий",
  "attempts_limit": 3,
  "starts_at": "2030-01-01T00:00:00+03:00",
  "ends_at": "2031-01-01T00:00:00+03:00",
  "material_url": "https://example.org/task"
}
```

**PATCH** — после начала приёма задание уже нельзя изменить или удалить.

```json
{
  "starts_at": "2026-01-01T00:00:00+03:00",
  "ends_at": "2031-01-01T00:00:00+03:00"
}
```

### 3. Сдача, проверки и оценка

| Операция | Токен | Что передать | Ответ |
|---|---|---|---|
| [`POST /submissions`](http://127.0.0.1:8000/docs#/Submissions/create_submission_api_v1_submissions_post) | `student` | Ключ сдачи и JSON ниже | `201`, сохраните `id` как `submission_id` |
| [`POST /submissions/{submission_id}/checks/code`](http://127.0.0.1:8000/docs#/Submissions/code_check_api_v1_submissions__submission_id__checks_code_post) | `professor` | `submission_id`, ключ проверки кода, без тела | `202` |
| [`POST /submissions/{submission_id}/checks/similarity`](http://127.0.0.1:8000/docs#/Submissions/similarity_check_api_v1_submissions__submission_id__checks_similarity_post) | `professor` | `submission_id`, ключ проверки сходства, без тела | `202` |
| [`PUT /submissions/{submission_id}/grade`](http://127.0.0.1:8000/docs#/Submissions/write_grade_api_v1_submissions__submission_id__grade_put) | `professor` | `submission_id` и JSON оценки ниже | `200` |

**POST** — замените `ASSIGNMENT_ID`. Информация о студенте берётся из токена. Приём открыт с `starts_at` включительно до `ends_at` исключительно.

```json
{
  "assignment_id": "ASSIGNMENT_ID",
  "source_url": "https://github.com/OnYyon/Python-Backend",
  "source_revision": "main"
}
```

После `202` подождите несколько секунд и обновите список проверок через GET с тем же `submission_id`. При `MOCK_CHECKER_FAIL=false` имитатор вернёт 100 баллов за код и 10% сходства. Он не запускает код из репозитория. При отсутствии `CHECK_QUEUE_URL` проверка останется в очереди.

**PUT** — итоговую оценку от 0 до 100 выставляет преподаватель. Повторный PUT обновляет её. Поле `comment` необязательно.

```json
{
  "value": 95,
  "comment": "Работа принята"
}
```

### 4. Удаление и отчисление

Для проверки удаления создайте **отдельный** курс и будущее задание с новыми ключами. Зачислите студента, пропустите PATCH задания и не отправляйте решение. Удаление демоданных для этого не требуется.

| Операция | Токен | Параметры пути, без тела | Ответ |
|---|---|---|---|
| [`DELETE /assignments/{assignment_id}`](http://127.0.0.1:8000/docs#/Assignments/delete_assignment_api_v1_assignments__assignment_id__delete) | `professor` | ID задания до начала приёма | `204` |
| [`DELETE /courses/{course_id}/students/{student_id}`](http://127.0.0.1:8000/docs#/Enrollments/unenroll_api_v1_courses__course_id__students__student_id__delete) | `admin` | ID курса и UUID зачисленного студента | `204` |
| [`DELETE /courses/{course_id}`](http://127.0.0.1:8000/docs#/Courses/delete_course_api_v1_courses__course_id__delete) | `admin` | ID курса без заданий и зачислений | `204` |

Ответ `204` не содержит тела. Если у курса остались задания или студенты, удаление вернёт `409`.

### 5. Служебный вебхук

[`POST /webhooks/checks`](http://127.0.0.1:8000/docs#/Webhooks/complete_check_api_v1_webhooks_checks_post) обычно вызывает mock checker. Для ручной проверки запустите проект с `DEMO_AUTH=true` и заданным `WEBHOOK_SECRET` в `.env`. В корне проекта выполните

```bash
uv run --frozen python run-webhook.py
```

Скрипт создаёт курс, зачисляет студента, создаёт задание, сдачу и проверку кода. ID сдачи и проверки сохраняются в `.webhook-demo.json`. Повторный запуск обновляет подпись без новой попытки. Чтобы создать новый набор данных, удалите этот файл.

Скопируйте значения в поля `x-timestamp` и `x-signature` (включая `sha256=`), последнюю строку — в **Request body**. Отправьте без изменения пробелов и переносов в течение 300 секунд. Bearer-токен не нужен. Ожидается `204`, даже если mock checker уже прислал тот же результат. Другой результат для завершённой проверки вернёт `409`.

### Если запрос не проходит

| Код | Что проверить |
|---|---|
| `400` | Формат UUID, обязательные поля, заголовок `Idempotency-Key`, даты и лишние поля в JSON |
| `401` | Токен в Authorize или подпись и время вебхука |
| `403` | Роль, принадлежность курса и владелец сдачи |
| `404` | ID, публикацию курса и зачисление студента. До выставления оценки запрос оценки тоже вернёт `404` |
| `409` | Поле `code` в ответе, повтор ключа, сроки задания и оставшиеся попытки |
| `429` | Подождите число секунд из заголовка `Retry-After` |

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
