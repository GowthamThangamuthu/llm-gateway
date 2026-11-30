from fastapi import APIRouter, HTTPException

from app.schemas import LLMRequest, LLMResponse
from app.llm import LLMClient


router = APIRouter()

llm_client = LLMClient()


@router.post("/generate", response_model=LLMResponse)
async def generate(request: LLMRequest):
    try:
        response_text = await llm_client.generate(
            prompt=request.prompt, temperature=request.temperature
        )

        return LLMResponse(response=response_text, model=llm_client.model, success=True)

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="LLM service is temporarily unavailable. Please try again later.",
        )
