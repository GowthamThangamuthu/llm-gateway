import logging

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas import LLMRequest, LLMResponse
from app.llm import LLMClient
from app.auth import require_api_key
from app.db import get_session
from app.exceptions import LLMUnavailableError, LLMBadResponseError
from app.services.request_logger import record as record_request


logger = logging.getLogger(__name__)

router = APIRouter()
llm_client = LLMClient()


@router.post("/generate", response_model=LLMResponse)
async def generate(
    request: LLMRequest,
    request_context: Request,
    api_key_hash: str = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
):
    try:
        response_text = await llm_client.generate(
            prompt=request.prompt,
            temperature=request.temperature,
        )

    except (LLMUnavailableError, LLMBadResponseError) as exc:
        try:
            await record_request(
                session,
                request_id=request_context.state.request_id,
                endpoint="/generate",
                api_key_hash=api_key_hash,
                model=llm_client.model,
                prompt=request.prompt,
                status="error",
                error=str(exc),
            )
        except Exception:
            logger.exception(
                "Failed to save failed request: %s",
                request_context.state.request_id,
            )

        raise

    try:
        await record_request(
            session,
            request_id=request_context.state.request_id,
            endpoint="/generate",
            api_key_hash=api_key_hash,
            model=llm_client.model,
            prompt=request.prompt,
            response=response_text,
            status="ok",
        )
    except Exception:
        logger.exception(
            "Failed to save successful request: %s",
            request_context.state.request_id,
        )

    return LLMResponse(
        response=response_text,
        model=llm_client.model,
        success=True,
    )
