# Business services

## Overview

Six services implement the operations available to HTTP handlers.

## Interface

- List, fetch, create, update and delete courses and assignments. Course updates accept a patch or full update. Assignment updates accept a patch. [teaching/courses.py:CoursesService] [teaching/assignments.py:AssignmentsService]
- List enrolled UUIDs by course, enroll or unenroll a student. [teaching/enrollments.py:EnrollmentsService]
- List submissions by assignment, student or status, create a submission or fetch one by ID. [assessment/submissions.py:SubmissionsService]
- List checks for a submission or start a check and receive `tuple[CheckRun, bool]`. [assessment/checks.py:ChecksService]
- Read or write a submission grade. [assessment/grades.py:GradesService]

## Invariants

- All operations are asynchronous and require an actor. [teaching/courses.py:CoursesService] [teaching/assignments.py:AssignmentsService] [teaching/enrollments.py:EnrollmentsService] [assessment/submissions.py:SubmissionsService] [assessment/checks.py:ChecksService] [assessment/grades.py:GradesService]
- Course, assignment and submission creation and check initiation require a UUID key. [teaching/courses.py:CoursesService.create_course] [teaching/assignments.py:AssignmentsService.create_assignment] [assessment/submissions.py:SubmissionsService.create_submission] [assessment/checks.py:ChecksService.start_check]

## Side Effects

Writes commit on successful context exit. Check requests also enqueue a message for dispatch_pending.

## Verification

Run `pytest` from the repository root.
