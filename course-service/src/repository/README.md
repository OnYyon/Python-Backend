# Persistence contract

## Overview

`CourseRepository` defines the storage operations a database adapter must implement.

## Interface

- Async methods cover courses, assignments, enrollment, submissions, checks, grades and idempotency records. [contract.py:CourseRepository]
- `transaction()` returns an async context manager. [contract.py:UnitOfWork] [contract.py:CourseRepository.transaction]
- A `tuple[UUID, str, UUID]` identifies a frozen record containing a payload string and a response object. [contract.py:IdempotencyIdentity] [contract.py:IdempotencyRecord]

## Invariants

- Reads return detached values. Authorization and business rules belong in services. [contract.py:CourseRepository]
- Group related reads and writes in a transaction to keep constraints and idempotency atomic. Adapters must serialize transactions and roll back on failure or cancellation. [contract.py:CourseRepository]

## Side Effects

- The contract declares saves, course and assignment deletion, and enrollment changes. The adapter in `repository/memory.py` also stores pending check messages. [contract.py:CourseRepository]

## Verification

Run `pytest` from the repository root.
