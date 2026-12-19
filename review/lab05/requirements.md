# Lab 5 evidence by assignment item

Scope includes unstaged and untracked source files. Paths below start at the repository root or course-service/src. See [assignment text](task.txt), [checks](checks.txt) and [fresh SQLite demo](demo.txt).

| PDF item | Verdict | Evidence |
| --- | --- | --- |
| 1. ER model | Partial | docs/course-service-er.svg and .drawio show eight tables and six arrows. They omit cardinality symbols. docs/lab-05.md explains them in prose. |
| 2. Image in repository | Met locally | git tracks docs/course-service-er.svg. Its current revision has local edits. The extra .drawio file is untracked. |
| 3. Dependencies | Met | pyproject.toml lines 14–17 include SQLAlchemy asyncio, asyncpg, Alembic and aiosqlite. Both database drivers worked. |
| 4. ORM | Met | repository/database/models.py lines 12–126 use AsyncAttrs and DeclarativeBase, foreign keys, composite keys, a unique grade per submission and five relationships with lazy="raise". External user UUIDs follow the stated ownership boundary. |
| 5. Repository and Unit of Work | Met | repository/contract.py, repository/database/repository.py and session.py. tests/test_lab05.py exercises rollback after flush, cancellation, conflict conversion, independent sessions and persistence across app restarts. |
| 6. Environment | Met | infrastructure/config.py and .env.example expose DATABASE_URL. app.py selects SQL storage when configured. |
| 7. Migration directory | Met | alembic.ini and migrations/versions/ contain two revisions. |
| 8. Alembic configuration | Met | migrations/env.py uses get_settings().database_url, Base.metadata and compare_type. |
| 9. Initial migration | Met | 0001 creates the schema. Fresh SQLite upgrade reached 0002. PostgreSQL current returned 0002 and check detected no pending operations. |
| 10. Seed and exercise | Met | scripts/lab05.py seeded ten courses then zero more. Fresh SQLite API totals for courses, assignments and submissions were 10/10/1 for admin, professor and student, 0/0/0 for student2. |
| 11. Revision switching | Met | tests/test_lab05.py lines 37–55 run head → 0001 → head on temporary SQLite, inspect an assignment index and run Alembic check. No downgrade on the working PostgreSQL database during review. |
| 12. Commit and push | Partial | Local lab commit 015987c exists. Current edits remain outside HEAD. main is three commits ahead of cached origin/main (240f31f). Live remote lookup required credentials. Remote publication of the earlier commit is unverified. |

## Practical objective

scripts/lab05.py measure counted 11 versus 2 SELECTs on ten courses with equal assignment IDs per course on both backends. The enrollment filter took one SELECT in isolation. This is a separate experiment. It does not measure total HTTP request cost. The API has no obligation to fetch related assignments for a plain course list.

## Recommendations in item 5

The adapter maps ORM values into separate Pydantic DTOs. It loads full rows in some queries. The PDF suggests narrower projections. The transaction context maps integrity and stale data failures to 409. Tests use inspect and the experiment uses SQLAlchemy events. These recommendations are distinct from the twelve deliverables.
