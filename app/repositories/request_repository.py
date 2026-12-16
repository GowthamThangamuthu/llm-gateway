from sqlalchemy.ext.asyncio import AsyncSession

from app.models import LLMRequest


async def save_request(
    session: AsyncSession,
    record: LLMRequest,
) -> None:
    try:
        session.add(record)
        await session.commit()
    except Exception:
        await session.rollback()
        raise