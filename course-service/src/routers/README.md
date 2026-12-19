# HTTP routes

## Overview

Business handlers delegate to services. `GET /service/` reports application health. [health.py:info]

## Interface

Business paths below are relative to `/api/v1`.

| Path | Methods | Source |
| --- | --- | --- |
| `/courses` | GET, POST | [teaching/courses.py:router] |
| `/courses/{course_id}` | GET, PATCH, PUT, DELETE | [teaching/courses.py:router] |
| `/courses/{course_id}/students` | GET | [teaching/enrollments.py:router] |
| `/courses/{course_id}/students/{student_id}` | POST, DELETE | [teaching/enrollments.py:router] |
| `/assignments` | GET, POST | [teaching/assignments.py:router] |
| `/assignments/{assignment_id}` | GET, PATCH, DELETE | [teaching/assignments.py:router] |
| `/submissions` | GET, POST | [assessment/submissions.py:router] |
| `/submissions/{submission_id}` | GET | [assessment/submissions.py:router] |
| `/submissions/{submission_id}/checks` | GET | [assessment/checks.py:checks] |
| `/submissions/{submission_id}/checks/code` | POST | [assessment/checks.py:code_check] |
| `/submissions/{submission_id}/checks/similarity` | POST | [assessment/checks.py:similarity_check] |
| `/submissions/{submission_id}/grade` | GET, PUT | [assessment/grades.py:router] |

## Invariants

- Pagination requires a nonnegative offset and a limit of 1–100. Course sorting uses a lowercase field name with optional underscores followed by `:asc` or `:desc`. [dependencies.py:Offset] [dependencies.py:Limit] [dependencies.py:Sort]
- Course, assignment and submission creation and both check requests declare a UUID `Idempotency-Key` header. [dependencies.py:IdempotencyKey] [teaching/courses.py:create_course] [teaching/assignments.py:create_assignment] [assessment/submissions.py:create_submission] [assessment/checks.py:code_check] [assessment/checks.py:similarity_check]
- Providers use the token validator and repository configured by the application. [dependencies.py:authenticate] [dependencies.py:get_courses_service]

## Side Effects

- Importing the package registers all seven route groups on the shared router. [__init__.py:router]

## Verification

Run `pytest` from the repository root.
