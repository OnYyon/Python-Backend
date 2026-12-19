# Лабораторная № 6. Надёжные HTTP-интеграции

[Задание](study/lab-06.pdf) · [Контракт](openapi.yml) · [Проверки отказов](../tests/unit/test_delivery.py)

## Поток данных

Course Service напрямую обращается по HTTP к одному сервису проверок. В рамках лабораторной он принимает команды двух типов, `CODE` и `SIMILARITY`. Сервис проверок сам знает, как получить исходный код по `submission_id`. Адрес для обратного вызова настраивает получатель. Проверка JWT выполняется локально.

1. Преподаватель или администратор запускает проверку. После RBAC и ABAC [ChecksService](../course-service/src/services/assessment/checks.py) сохраняет запуск, статус сдачи и сообщение Outbox в одной транзакции. HTTP 202 означает постановку в очередь.
2. [Отправитель](../course-service/src/infrastructure/checks.py) читает неподтверждённые сообщения и освобождает соединение с БД. Адаптер CheckPublisher изолирует сервисный слой от HTTP. Он отправляет POST на CHECK_QUEUE_URL с JSON полями id, submission_id, type, status, created_at. Заголовок Idempotency-Key совпадает с id запуска на всех попытках.
3. Ответ 2xx означает, что внешний сервис взял ответственность за команду. После подтверждения отправитель заполняет published_at. Если процесс остановится до записи подтверждения, команда будет отправлена повторно. Получатель должен устранять дубли по Idempotency-Key. Начиная с [лабораторной № 7](lab-07.md) отправку выполняет Celery Worker. Для неё нужны Beat, Worker и общий PostgreSQL.
4. Внешний сервис хранит результат до получения HTTP 204 от webhook. Если ответ потерян, произошёл таймаут или вернулся 5xx, он должен повторить отправку с актуальной подписью. Course Service сам не опрашивает исполнителя. Для сохранности данных при перезапуске нужен PostgreSQL.

## Правила HTTP-клиента

[Клиент](../course-service/src/infrastructure/http/resilience.py) использует httpx2. Настройки читаются при запуске из окружения или .env. Все интервалы указаны в секундах.

| Переменная | По умолчанию | Поведение |
|---|---:|---|
| CHECK_QUEUE_URL | отсутствует | Без адреса фоновая отправка выключена, записи остаются в Outbox |
| CHECK_POLL_INTERVAL | 5 | Пауза между обходами очереди |
| CHECK_CONCURRENCY | 5 | Bulkhead ограничивает число параллельных операций одного клиента |
| CHECK_TIMEOUT | 3 | Timeout на попытку целиком, включая чтение ответа |
| CHECK_RETRIES | 2 | Retry даёт до трёх попыток за обход при сетевой ошибке, 408, 429 или 5xx |
| CHECK_BACKOFF | 0.25 | Задержка растёт вдвое, по умолчанию 0.25 и 0.5 |
| CHECK_FAILURE_THRESHOLD | 3 | Circuit Breaker открывается после трёх подряд исчерпанных серий попыток |
| CHECK_COOLDOWN | 30 | После паузы допускается одна пробная операция. При новом сбое пауза начинается заново |
| WEBHOOK_SECRET | отсутствует | Отдельный общий секрет длиной от 32 символов. Без него подписи отклоняются |
| WEBHOOK_TOLERANCE | 300 | Допустимое отклонение времени отправки в обе стороны |

Остальные HTTP-ошибки, например 400, не вызывают немедленного повтора. Команда остаётся в Outbox до следующего обхода. Постоянные ошибки требуют исправления конфигурации или данных. Отдельной очереди для них нет.

## Подписанный результат

`POST /api/v1/webhooks/checks` использует два заголовка. X-Timestamp содержит секунды Unix. X-Signature содержит префикс sha256= и шестнадцатеричную HMAC-SHA256 от байтов времени, точки и исходного тела запроса. Для внешнего сервера используйте HTTPS. Не используйте JWT_SECRET для подписи webhook.

Формат одного события — один окончательный результат на check_id. Обновление проверки, подтверждение оставшейся записи Outbox и пересчёт статуса сдачи проходят в одной транзакции. Параллельные записи в PostgreSQL сериализует существующая блокировка Unit of Work. До завершения всех запусков сдача остаётся CHECKING. Затем учитывается последний запуск каждого типа. Если хотя бы один не прошёл, статус FAILED, иначе CHECKED.

| Код | Значение |
|---|---|
| 204 | Результат зафиксирован или такой же результат уже был принят |
| 400 | Неверное тело или пропущен обязательный заголовок |
| 401 | Подпись неверна, секрет отключён или время вне допустимого окна |
| 404 | Запуск с таким check_id не найден |
| 409 | У завершённой проверки уже есть другой результат |

## Демонстрация

Настройте PostgreSQL по [лабораторной № 5](lab-05.md). Для демонстрации webhook можно не задавать CHECK_QUEUE_URL. В одном терминале выполните команды ниже. Секрет останется в окружении этого терминала.

```bash
export WEBHOOK_SECRET=$(uv run --no-sync python -c 'import secrets; print(secrets.token_hex(32))')
DEMO_AUTH=true uv run --no-sync uvicorn src.main:app --no-proxy-headers --app-dir course-service &
```

В [Swagger](http://127.0.0.1:8000/docs) авторизуйтесь как professor. Получите submission_id через GET /api/v1/submissions. Запустите POST /api/v1/submissions/{submission_id}/checks/code с новым UUID в Idempotency-Key. Скопируйте поле id из ответа 202. В том же терминале отправьте результат дважды.

```bash
export CHECK_ID='вставьте UUID проверки'
uv run --no-sync python - <<'PY'
import hmac
import json
import os
import time

import httpx2

body = json.dumps({
    "check_id": os.environ["CHECK_ID"],
    "passed": True,
    "score": 95,
    "result": {"tests": 19},
}).encode()
timestamp = str(int(time.time()))
message = timestamp.encode() + b"." + body
digest = hmac.new(os.environ["WEBHOOK_SECRET"].encode(), message, "sha256").hexdigest()
headers = {
    "Content-Type": "application/json",
    "X-Timestamp": timestamp,
    "X-Signature": "sha256=" + digest,
}
url = "http://127.0.0.1:8000/api/v1/webhooks/checks"
for payload in (body, body, body.replace(b'"score": 95', b'"score": 94')):
    print(httpx2.post(url, content=payload, headers=headers).status_code)
PY
```

Ожидаемые ответы — 204, 204, 401. GET /api/v1/submissions/{submission_id}/checks покажет PASSED и 95 баллов. Чтобы остановить сервер, верните фоновый процесс на передний план командой fg и нажмите Ctrl+C.

## Автоматические проверки

```bash
uv run --frozen pytest -q tests/unit/test_delivery.py tests/integration/test_webhook.py
```

Тест отправителя имитирует HTTP 503 и проверяет повтор с тем же ключом. Тест вебхука проверяет подпись, повторную доставку и конфликт результатов.
