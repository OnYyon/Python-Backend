"""SQL persistence types. HTTP handlers only receive Pydantic values."""

from datetime import datetime
from typing import ClassVar
from uuid import UUID

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    String,
)
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(AsyncAttrs, DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
        }
    )
    type_annotation_map: ClassVar = {datetime: DateTime(timezone=True)}


class Timestamped:
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]


class CourseRow(Timestamped, Base):
    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint(
            "status IN ('DRAFT','PUBLISHED','COMPLETED','ARCHIVED')",
            name="status",
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    professor_id: Mapped[UUID]
    title: Mapped[str] = mapped_column(String(256))
    description: Mapped[str] = mapped_column(String(2048))
    status: Mapped[str] = mapped_column(String(16))
    assignments: Mapped[list[AssignmentRow]] = relationship(
        lazy="raise", order_by="AssignmentRow.id"
    )
    enrollments: Mapped[list[EnrollmentRow]] = relationship(lazy="raise")


class EnrollmentRow(Base):
    __tablename__ = "enrollments"
    course_id: Mapped[UUID] = mapped_column(ForeignKey("courses.id"), primary_key=True)
    student_id: Mapped[UUID] = mapped_column(primary_key=True)


class AssignmentRow(Timestamped, Base):
    __tablename__ = "assignments"
    __table_args__ = (
        CheckConstraint("starts_at < ends_at", name="window"),
        CheckConstraint("attempts_limit BETWEEN 3 AND 10", name="attempts"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    course_id: Mapped[UUID] = mapped_column(ForeignKey("courses.id"))
    title: Mapped[str] = mapped_column(String(256))
    description: Mapped[str] = mapped_column(String(4096))
    attempts_limit: Mapped[int]
    starts_at: Mapped[datetime]
    ends_at: Mapped[datetime]
    material_url: Mapped[str | None] = mapped_column(String(2048))
    submissions: Mapped[list[SubmissionRow]] = relationship(lazy="raise")


class SubmissionRow(Base):
    __tablename__ = "submissions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('SUBMITTED','CHECKING','CHECKED','FAILED')",
            name="status",
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    assignment_id: Mapped[UUID] = mapped_column(ForeignKey("assignments.id"))
    student_id: Mapped[UUID]
    source_url: Mapped[str] = mapped_column(String(2048))
    source_revision: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(16))
    submitted_at: Mapped[datetime]
    checks: Mapped[list[CheckRow]] = relationship(lazy="raise")
    grade: Mapped[GradeRow | None] = relationship(lazy="raise")


class CheckRow(Base):
    __tablename__ = "checks"
    __table_args__ = (
        CheckConstraint("score BETWEEN 0 AND 100", name="score"),
        CheckConstraint("type IN ('CODE','SIMILARITY')", name="type"),
        CheckConstraint(
            "status IN ('QUEUED','RUNNING','PASSED','FAILED')",
            name="status",
        ),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True)
    submission_id: Mapped[UUID] = mapped_column(ForeignKey("submissions.id"))
    type: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(16))
    score: Mapped[float | None]
    result: Mapped[dict[str, object] | None] = mapped_column(JSON(none_as_null=True))
    created_at: Mapped[datetime]
    completed_at: Mapped[datetime | None]


class GradeRow(Timestamped, Base):
    __tablename__ = "grades"
    __table_args__ = (CheckConstraint("value BETWEEN 0 AND 100", name="score"),)
    id: Mapped[UUID] = mapped_column(primary_key=True)
    submission_id: Mapped[UUID] = mapped_column(
        ForeignKey("submissions.id"),
        unique=True,
    )
    graded_by: Mapped[UUID]
    value: Mapped[float]
    comment: Mapped[str] = mapped_column(String(4096))


class IdempotencyRow(Base):
    __tablename__ = "idempotency_keys"
    actor_id: Mapped[UUID] = mapped_column(primary_key=True)
    operation: Mapped[str] = mapped_column(String(64), primary_key=True)
    key: Mapped[UUID] = mapped_column(primary_key=True)
    payload: Mapped[str]
    response: Mapped[dict[str, object]] = mapped_column(JSON)


class OutboxRow(Base):
    __tablename__ = "outbox_events"
    check_id: Mapped[UUID] = mapped_column(ForeignKey("checks.id"), primary_key=True)
    payload: Mapped[dict[str, object]] = mapped_column(JSON)
    created_at: Mapped[datetime]
    published_at: Mapped[datetime | None]
    dispatch_after: Mapped[datetime | None]


Index("ix_courses_professor_status", CourseRow.professor_id, CourseRow.status)
Index("ix_assignments_course", AssignmentRow.course_id)
Index(
    "ix_enrollments_student_course",
    EnrollmentRow.student_id,
    EnrollmentRow.course_id,
)
Index("ix_submissions_attempts", SubmissionRow.assignment_id, SubmissionRow.student_id)
Index("ix_submissions_student", SubmissionRow.student_id)
Index("ix_checks_submission", CheckRow.submission_id)
Index("ix_outbox_pending", OutboxRow.published_at, OutboxRow.created_at)
