from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import LLMRequest


async def get_usage_summary(
    session: AsyncSession,
    *,
    api_key_hash: str,
    days: int,
) -> dict:

    start_date = datetime.now(timezone.utc) - timedelta(days=days)

    statement = select(
        func.count(LLMRequest.id).label("total_requests"),
        func.count(case((LLMRequest.status == "ok", 1))).label("successful_requests"),
        func.count(case((LLMRequest.status == "error", 1))).label("failed_requests"),
        func.coalesce(func.sum(LLMRequest.input_tokens), 0).label("total_input_tokens"),
        func.coalesce(func.sum(LLMRequest.output_tokens), 0).label(
            "total_output_tokens"
        ),
        func.coalesce(func.sum(LLMRequest.cost_usd), 0).label(
            "total_estimated_cost_usd"
        ),
        func.coalesce(func.avg(LLMRequest.latency_ms), 0).label("average_latency_ms"),
    ).where(
        LLMRequest.api_key_hash == api_key_hash,
        LLMRequest.created_at >= start_date,
    )

    result = await session.execute(statement)

    return dict(result.one()._mapping)
