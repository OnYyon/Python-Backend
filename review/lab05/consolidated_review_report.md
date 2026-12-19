# Lab 5 — Current working tree

[Item-by-item evidence](requirements.md) · [PDF](../../docs/study/lab-05.pdf) · [Run log](checks.txt) · [Fresh demo](demo.txt) · [Input inventory](inputs.txt)

Ten of twelve numbered items are met locally. Items 1 and 12 are partial. This counts requirements without assigning a grade. The practical N+1 objective passed on PostgreSQL and SQLite. No blocking failure surfaced in the tested persistence scenarios.

## Before submission

- 🟡 A1 Major — Restore relationship cardinalities. [Target](../../docs/lab-05.md), “Данные и связи”, describes the relationships, while the embedded [SVG](../../docs/course-service-er.svg) has plain arrows. PDF item 1 requires cardinalities on the diagram itself. Use crow’s foot endpoints in both files. Each assignment, enrollment, submission and check belongs to exactly one parent, with zero or more children per parent. A submission has zero or one grade. A check has zero or one outbox row. Model student to course as many-to-many through enrollments. An external student identifier can be labeled without adding a local user table. Verify on the rendered image alone.
- 🟡 A2 Major — Deliver the current tree. [Target](../../docs/lab-05.md), “Задание”, PDF item 12. Publication status of commit 015987c is **unverified**. Current moves, updated imports and diagram edits remain outside HEAD. Include new packages together with deletions and updated callers. Exclude local README/ADR and review materials. Verify a fresh checkout from the submitted remote branch contains the new paths and passes pytest. No commit or push was requested in this review.

## Optional improvements

- 🟢 A3 Nit — In “Эксперимент N+1” specify that measure reads one DATABASE_URL. To reproduce SQLite in a separate shell, export DATABASE_URL=sqlite+aiosqlite:////tmp/lab05-demo.db with an unused path, run migrations, seed and measure in that shell. Clarify that the first case executes one assignment query per course. Both reported counts reproduced.
- 🟢 A4 Nit — In “Данные и связи” state that the receiver must deduplicate by check UUID. Delivery followed by a crash before acknowledgement can lead to retries. Explain that CHECK_QUEUE_URL enables automatic sending and is unnecessary for the seeded demo.
- 🟢 A5 Nit — Introduce the practical goal and explain that student is enrolled while student2 has no demo enrollments.
- 🟢 A6 Nit — Query counts measure round trips. Course and submission pages can still load complete filtered collections into Python. If volume grows, test SQL filtering, stable ordering, counts and pagination against existing access rules.
- 🟢 A7 Nit — Global serialization is documented. Consider finer locking only after measuring contention. The assignment requires no concurrency target or separate locking alternatives study.

The PDF governs priority. Reproduced results and external documentation caveats do not warrant the same priority as missing deliverables.

## Traceability

| Finding | Action |
| --- | --- |
| PDF 1 and diagram inspection | A1 |
| PDF 12 and Git inspection | A2 |
| R1, S2, I1 | A3 |
| Z1, R3, D3, S1, I2 | A4 |
| R2, T1 | A5 |
| C1, D2, I3 | A6 |
| C2, D1, I3 | A7 |

## Review scope

[Initial review](zoom_out_report.md) · [Comprehension](comprehension_report.md) · [Critics](critic_report.md) · [Intermediate review](intermediate_zoom_out_report.md)

Stages 5–8 covered the full report. There is no separate implementation plan. The independent runtime and source checks supplement these stages. Local Swagger was excluded. The tests used an isolated PostgreSQL test database for SQL scenarios and temporary SQLite for the migration round trip. The working PostgreSQL database was checked without downgrading it.
