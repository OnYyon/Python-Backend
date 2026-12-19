# EGM drift report — 2026-12-19

## course-service/src/models/README.md

*   **[Medium] Unexplained deviation**: The timezone rule is too broad.
    *   Design: course-service/src/models/README.md:19 says assignment dates require timezone information.
    *   Code: course-service/src/models/assignments.py:14–15,23–24,30–31 requires aware start and end times but uses plain datetime for creation and update timestamps.
    *   Priority: A client could assume all timestamps carry an offset.
    *   Proposed action: Design correction — narrow the rule to starts_at and ends_at.

*   **[Low] Unexplained deviation**: Validation limits and enum values are missing.
    *   Design: course-service/src/models/README.md:9–19 covers model types and selected constraints.
    *   Code: course-service/src/models/common.py:7–10 and grades.py:12 limit text, URLs and comments. courses.py:8–12, submissions.py:11–15, checks.py:14–18 and identity.py:6–9 define statuses and roles.
    *   Priority: Readers must inspect the schemas to construct valid payloads.
    *   Proposed action: Design correction — include the limits and allowed values.

## course-service/src/routers/README.md

*   **[Low] Unexplained deviation**: The route table omits declared success statuses and list defaults.
    *   Design: course-service/src/routers/README.md:13–28 lists methods and query bounds.
    *   Code: course-service/src/routers/courses.py:16–20,25,51 declares offset 0, limit 10, descending creation order, filters and 201/204 responses. checks.py:27,40 declares 202.
    *   Priority: Client authors need these details when preparing for implemented handlers.
    *   Proposed action: Design correction — label defaults and success codes as declarations alongside the current stub behavior.

## course-service/src/services/README.md

*   **[Low] Unexplained deviation**: Course and assignment list parameters are missing.
    *   Design: course-service/src/services/README.md:9 summarizes list operations.
    *   Code: course-service/src/services/courses.py:13–18 includes sorting, status and professor filters. course-service/src/services/assignments.py:12 includes a nullable course filter and pagination.
    *   Priority: Implementers must consult signatures to identify required arguments.
    *   Proposed action: Design correction — list the pagination and filter parameters.

## README.md

No drift detected.

## course-service/README.md

No drift detected.

## course-service/src/README.md

No drift detected.

## course-service/src/infrastructure/README.md

No drift detected.

## course-service/src/repository/README.md

No drift detected.
