# Stage 7 — Critic findings

## Design

- D1 Major. docs/lab-05.md lines 45–49 discuss global locking without comparing per-resource locks or serializable transactions with retry.
- D2 Major. Lines 78–86 measure query count. repository/database/repository.py lines 139–156 loads all matching submissions before services/assessment/submissions.py lines 30–34 filters and pages them. Document the limit and use SQL pagination at scale.
- D3 Nit. Line 39 assumes receiver deduplication. services/assessment/outbox.py lines 13–27 can redeliver after publication before acknowledgement.

## Structure

- T1 Nit. Lines 5–7 leave the practical objective implicit. Add a sentence on the async repository, Unit of Work, migrations and N+1.
- The structure reviewer considers the N+1 comparison sufficient alternatives coverage. Headings, tables, fences and internal links pass.

## Style

- S1 Major. Line 39 presents an external guarantee as observed. Say the receiver must deduplicate by check UUID.
- S2 Nit. Line 82 should specify ten courses and one assignment query per course.
