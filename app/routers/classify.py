from fastapi import APIRouter, Depends

from app.auth import require_api_key
from app.llm import LLMClient
from app.schemas import ClassifyRequest, ClassifyResponse

router = APIRouter(dependencies=[Depends(require_api_key)])

llm_client = LLMClient()


@router.post("/classify", response_model=ClassifyResponse)
async def classify(request: ClassifyRequest):
    return await llm_client.classify(request.text)
