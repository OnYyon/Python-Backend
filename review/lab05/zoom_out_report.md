# Stage 5 — Initial zoom out

No architectural blocker found.

- Z1 · Nit. docs/lab-05.md, Data and relationships, assumes the recipient removes duplicates. course-service/src/infrastructure/checks.py lines 18–25 establish only that the sender supplies the check UUID. State this as an external requirement.
- C1 · Nit. The single SELECT measured under N+1 still loads all visible courses before filtering, sorting and pagination (repository/database/repository.py lines 72–82 and services/teaching/courses.py lines 39–47). For larger lists consider a page query and count with stable ordering across adapters.
- C2 · Nit. Transactions documents a global PostgreSQL lock (repository/database/session.py lines 68–70). If contention becomes measurable, investigate resource locks with consistent ordering and concurrency tests. This is optional for lab 5.

No false compromise detected
