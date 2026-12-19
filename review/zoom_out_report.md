# Stage 5 — Initial review
Both independent reviewers read README.md and 27 context files.

- Z1 Nit. README.md, “Демонстрация в Swagger”, steps 3–4. Switch from student to admin before enrollment. Otherwise POST returns 403 (docs/openapi.yml, lines 150–156).
- Z2 Nit. README.md, ADR-004, “Transactional Outbox”. A persistent error for the first check blocks subsequent messages in services/outbox.py. State the ordering limit. For independent deliveries, retain failures and continue with other messages, recognizing that order may change.

No false compromise detected. The single-process limitation is explicit. Both transaction patterns serve lab 4 requirements.
