"""lookup_indexes

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-19 15:18:10.558806

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index("ix_assignments_course", "assignments", ["course_id"], unique=False)
    op.create_index("ix_checks_submission", "checks", ["submission_id"], unique=False)
    op.create_index(
        "ix_courses_professor_status", "courses", ["professor_id", "status"], unique=False
    )
    op.create_index(
        "ix_enrollments_student_course", "enrollments", ["student_id", "course_id"], unique=False
    )
    op.create_index(
        "ix_outbox_pending", "outbox_events", ["published_at", "created_at"], unique=False
    )
    op.create_index(
        "ix_submissions_attempts", "submissions", ["assignment_id", "student_id"], unique=False
    )
    op.create_index("ix_submissions_student", "submissions", ["student_id"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_submissions_student", table_name="submissions")
    op.drop_index("ix_submissions_attempts", table_name="submissions")
    op.drop_index("ix_outbox_pending", table_name="outbox_events")
    op.drop_index("ix_enrollments_student_course", table_name="enrollments")
    op.drop_index("ix_courses_professor_status", table_name="courses")
    op.drop_index("ix_checks_submission", table_name="checks")
    op.drop_index("ix_assignments_course", table_name="assignments")
