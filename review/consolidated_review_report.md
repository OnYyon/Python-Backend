# Course Service — labs 1–4 review, 2026-12-19

**Decision.** Lab 3 still has an unmet practical requirement. Lab 4 demonstrates local transaction behavior. Its queue is process-local and has no running sender. Start the ORM work after recording the API behavior and addressing the lab 3 gaps.

## Scope and evidence

Reviewed the main working tree at 30850c9, all nine project README files, labs 2–4 PDFs, photos of API sketches and the lab 1 branch dev at 4f5a9a6. No lab 1 assignment sheet was available. The dev tests ran in a separate archive with Python 3.15. Four passed. This checks the recorded behavior only. The dev commit is outside main.

- Lab 2. OpenAPI validator passed. The documented generator ran in a temporary directory and produced an importable application with 12 paths. Generated files are absent on a fresh checkout. The links to generated files in docs/lab-02.md require running the generator.
- Labs 3–4. Five tests passed on Python 3.14 with 96.56% coverage. Ruff lint and ty passed. See [HTTP probes](probe.txt), [concurrency results](concurrency.txt) and [server log](server.log). Swagger HTML, health and OpenAPI returned 200. Health returned healthy=true. The server was stopped. No browser interaction tested.
- [Inputs](context.txt) include readable PDF text exports, [Swagger](swagger.html) and [health](health.json). The [runtime schema](runtime.json) came from the local server. Run probes from the project root using the commands in [probe.py](probe.py) and [concurrency.py](concurrency.py).
- EGM stages 5–8 used fresh reviewers. README.md contains a runbook and ADR, no implementation plan. Stage 9 is inapplicable. Direct implementation checks above supplement the document review.

## Prioritized actions

### 🔴 B1 — Lab 3 external call

README.md, “Лабораторная № 4. Запуск”, describes a local directory. [Lab 3](lab3.txt), “Практический результат”, requires an asynchronous external call with a timeout and concurrency cap. src/infrastructure/local.py returns a generated name, and src/services/enrollments.py awaits each lookup sequentially. The repository lock only covers data. Add a StudentDirectory adapter with configurable deadline and shared concurrency limit. Test a delayed stub across simultaneous requests, measure peak requests, verify a controlled timeout and ensure the storage lock stays free. No external service or delay experiment was found in the submitted implementation.

### 🟡 M1 — Lab 3 token validation

README.md, “Токены общедоступны”, and docs/lab-02.md, “Безопасность и повтор запросов”. DemoTokens maps three fixed words to users. No provider-backed validator or JWT verification is configured. Without demo mode the default app denies protected calls. Preserve the local demo and supply a validator meeting lab 3 item 2 and the documented token contract. Test missing, invalid and expired tokens. A missing token returns UNAUTHORIZED while the example uses TOKEN_MISSING.

### 🟡 M2 — API contract and tests

README.md, “Демонстрация в Swagger”, points to POST /api/v1/courses. All 22 public method/path pairs exist. All 22 runtime response-code sets differ from docs/openapi.yml. For course creation Swagger shows 201 and 422. The contract lists 201, 400, 401, 403, 409. An authenticated invalid POST returned 400 with a matching request ID. Describe actual problem responses and compare published schemas in CI. Tests cover GET /courses/{course_id} only after deletion (404). Add 200 and visibility assertions. See [probe output](probe.txt).

### 🟡 M3 — Queue progress

README.md, ADR-004, “Transactional Outbox”. A timeout exits dispatch_pending before the next message. Two passes invoked CODE twice and SIMILARITY zero times. Both messages remained pending. The recorded rollback test and a real task cancellation passed. Document one consumer and ordering assumptions. Before enabling automatic delivery, decide whether independent checks can proceed past failures. Verify retry limits, failed-message handling and recipient deduplication by run.id. Persistence across restart is outside the memory demo.

### 🟡 M4 — Submission and reproducibility

README.md, “Проверка”, and [lab 4 item 7](lab4.txt). Local main is one commit ahead of the stored origin/main reference. Live remote verification failed because GitHub credentials were unavailable. Seven local course-service README files remain untracked. Local formatting changed during review. At the last check Ruff requested formatting for services/enrollments.py and services/outbox.py under course-service/src. Review the diff, rerun formatting and tests, then verify the intended files and commit are on the submission branch. No source edits or push performed during review.

### 🟢 N1 — Walkthrough and wording

README.md, “Демонстрация в Swagger”, steps 3–5. Switch back to admin before enrollment. Identify POST /api/v1/assignments and GET /api/v1/submissions/{submission_id}/checks, fresh UUID keys and role switching. Place reload and credential warnings next to launch. Give “Последствия” its own heading. Clarify that RequestKey deduplicates HTTP requests only. The preceding paragraph already assigns delivery deduplication to the recipient. Retain the SQLAlchemy example as motivation for the repository boundary.

## Traceability

| Review source | Action |
|---|---|
| [Initial](zoom_out_report.md) Z1 / Z2 | N1 / M3 |
| [Comprehension](comprehension_report.md) findings 1–3 | N1. A documentation omission can cause a 403 but needs no authorization change. |
| [Critics](critic_report.md) D1 / D2 / S1 / W1–W4 | M3 / N1 / N1 / N1. W1 is a wording issue given the explicit run.id rule. |
| Implementation checks | B1, M1–M4 |
| [Scope check](intermediate_zoom_out_report.md) I1 / I2 / I3 | N1 / M3 / N1. M3 matters before automatic dispatch, not as a lab 4 acceptance requirement. Retain the short adapter examples for teaching. |
