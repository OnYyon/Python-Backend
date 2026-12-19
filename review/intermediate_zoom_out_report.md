# Stage 8 — Scope check
Reviewer read README.md, all 27 listed context files, three prior reports, persona and standard.

- I1 Major for walkthrough. README.md, “Демонстрация в Swagger”, steps 3–4. Switch to admin before enrollment to avoid 403.
- I2 Nit for lab 4. README.md, “Transactional Outbox”. One sender runs sequentially. An error stops the pass. Retry scheduling and quarantine exceed lab 4. The text already distinguishes HTTP and delivery deduplication.
- I3 Nit. Consider omitting future adapter examples from Repository and Adapter. Existing code demonstrates both boundaries.

Keep the architecture comparison, GoF discussion, Unit of Work and Outbox required by lab 4.
