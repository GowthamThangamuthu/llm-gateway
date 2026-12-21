import hashlib
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import SessionLocal
from app.models import LLMRequest
from app.repositories.request_repository import save_request
from app.services.cost_calculator import calculate_estimated_cost

logger = logging.getLogger(__name__)


async def record(
    session: AsyncSession,
    *,
    request_id: str,
    endpoint: str,
    api_key_hash: str,
    model: str,
    prompt: str,
    response: str | None = None,
    status: str = "ok",
    error: str | None = None,
    input_tokens: int = 0,
    output_tokens: int = 0,
    latency_ms: int = 0,
) -> None:

    prompt_value = prompt if settings.log_prompts else None

    prompt_hash = (
        None
        if settings.log_prompts
        else hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    )

    prompt_length = None if settings.log_prompts else len(prompt)

    estimated_cost = calculate_estimated_cost(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )
    request_record = LLMRequest(
        request_id=request_id,
        endpoint=endpoint,
        api_key_hash=api_key_hash,
        model=model,
        prompt=prompt_value,
        prompt_hash=prompt_hash,
        prompt_length=prompt_length,
        response=response,
        status=status,
        error=error,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        latency_ms=latency_ms,
        cost_usd=estimated_cost,
    )

    await save_request(session, request_record)


async def record_in_background(**kwargs) -> None:
    try:
        async with SessionLocal() as session:
            await record(session, **kwargs)

    except Exception:
        logger.exception("Failed to save request log in background")
