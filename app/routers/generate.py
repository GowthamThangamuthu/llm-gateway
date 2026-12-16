from fastapi import APIRouter, Depends, Request
from app.schemas import LLMRequest, LLMResponse
from app.llm import LLMClient
from app.auth import require_api_key
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_session
from app.models import LLMRequest as LLMRequestRecord
from app.repositories.request_repository import save_request

router = APIRouter()
llm_client = LLMClient()


@router.post("/generate", response_model=LLMResponse)
async def generate(
    request: LLMRequest,
    request_context: Request,
    api_key_hash: str = Depends(require_api_key),
    session: AsyncSession = Depends(get_session),
):
    response_text = await llm_client.generate(
        prompt=request.prompt, temperature=request.temperature
    )

    record = LLMRequestRecord(
        request_id=request_context.state.request_id,
        endpoint="/generate",
        api_key_hash=api_key_hash,
        model=llm_client.model,
        prompt=request.prompt,
        response=response_text,
        status="ok",
    )
    await save_request(session, record)

    return LLMResponse(response=response_text, model=llm_client.model, success=True)
