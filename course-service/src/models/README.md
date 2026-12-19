# Course Service models

## Overview

Request and response models share field constraints across the HTTP and service layers.

## Interface

- Course writes use `CourseCreate`, `CourseUpdate` or `CoursePatch`. Assignment writes use `AssignmentCreate` or `AssignmentPatch`. [teaching/courses.py:Course] [teaching/assignments.py:Assignment] [__init__.py:CoursePatch]
- Submissions identify a source revision. Checks track code or similarity results, and grades record the grader. [assessment/submissions.py:Submission] [assessment/checks.py:CheckRun] [assessment/checks.py:CheckType] [assessment/grades.py:Grade]
- `Actor` carries a UUID and role. `Student` references an enrolled account by UUID. [identity.py:Actor] [teaching/students.py:Student]
- `Page[T]` pairs data with offset, limit and total. `ServiceInfo` declares health metadata. [pagination.py:Page] [pagination.py:Pagination] [health.py:ServiceInfo]
- Import `ServiceError` from `src.models.errors`. Its serializer supplies the current request ID and path. [errors.py:ServiceError.to_dict]

## Invariants

- `Schema` rejects extra fields and accepts attribute-based input. [common.py:Schema]
- `Score` must be finite and within 0–100. `Attempts` requires a strict integer from 3 to 10. [common.py:Score] [common.py:Attempts]
- Assignment dates require timezone information. Submission revisions contain 1–128 characters. [teaching/assignments.py:AssignmentCreate] [assessment/submissions.py:SubmissionCreate]

## Side Effects

- Constructing a service error fills an empty title from the HTTP status phrase. [errors.py:ServiceError.__post_init__]

## Verification

Run `pytest` from the repository root.
