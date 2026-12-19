# Stage 7 — Critic review
Design, structural and style reviewers each read README.md and all 27 context files.

- D1 Major. README.md, “Transactional Outbox” and “Последствия”. A failing head message prevents later deliveries. Document single consumer behavior and define retry and quarantine policy before background delivery.
- D2 Nit. README.md, “Демонстрация в Swagger”. Switch back to admin before enrollment. Show fresh UUID keys for creation requests.
- S1 Nit. Promote “Последствия” to a separate heading outside “Паттерны GoF”. All local links in the root document resolve.
- W1 Major as submitted. README.md, “Идемпотентность”. Clarify that RequestKey handles HTTP retries only. Recipients deduplicate by run.id. The previous paragraph already specifies the recipient obligation.
- W2 Nit. Put local-only credentials and memory loss warnings beside the start command.
- W3 Nit. Explain role switching before first use and specify enrollment as admin.
- W4 Nit. Consider dropping speculative SQLAlchemy detail from the Repository paragraph.
