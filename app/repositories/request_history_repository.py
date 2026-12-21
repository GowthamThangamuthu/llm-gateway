from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import LLMRequest


async def get_request_history(
    session: AsyncSession,
    *,
    api_key_hash: str,
    limit: int,
    before_created_at: datetime | None = None,
    before_id: UUID | None = None,
) -> tuple[list[LLMRequest], bool]:

    statement = select(LLMRequest).where(LLMRequest.api_key_hash == api_key_hash)

    if before_created_at is not None and before_id is not None:
        statement = statement.where(
            or_(
                LLMRequest.created_at < before_created_at,
                and_(
                    LLMRequest.created_at == before_created_at,
                    LLMRequest.id < before_id,
                ),
            )
        )

    statement = statement.order_by(
        LLMRequest.created_at.desc(),
        LLMRequest.id.desc(),
    ).limit(limit + 1)

    result = await session.execute(statement)
    records = list(result.scalars().all())

    has_more = len(records) > limit

    return records[:limit], has_more
