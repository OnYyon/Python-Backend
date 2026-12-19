from datetime import timedelta
from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncEngine

from src.repository.database.models import OutboxRow


async def reserve_checks(
    engine: AsyncEngine,
    limit: int,
    lease_seconds: int,
) -> list[UUID]:
    eligible = (
        select(OutboxRow.check_id)
        .where(
            OutboxRow.published_at.is_(None),
            or_(
                OutboxRow.dispatch_after.is_(None),
                OutboxRow.dispatch_after <= func.now(),
            ),
        )
        .order_by(OutboxRow.created_at, OutboxRow.check_id)
        .limit(limit)
        .with_for_update(skip_locked=True)
        .cte("eligible")
    )

    reserve = (
        update(OutboxRow)
        .where(OutboxRow.check_id == eligible.c.check_id)
        .values(dispatch_after=func.now() + timedelta(seconds=lease_seconds))
        .returning(OutboxRow.check_id)
    )

    async with engine.begin() as connection:
        return list(await connection.scalars(reserve))
