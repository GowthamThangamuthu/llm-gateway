from sqlalchemy.ext.asyncio import AsyncSession

from app.models import LLMRequest
from app.repositories.request_repository import save_request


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
) -> None:

    record = LLMRequest(
        request_id=request_id,
        endpoint=endpoint,
        api_key_hash=api_key_hash,
        model=model,
        prompt=prompt,
        response=response,
        status=status,
        error=error,
    )

    await save_request(session, record)
