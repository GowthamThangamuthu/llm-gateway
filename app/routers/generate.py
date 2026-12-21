import time

from fastapi import APIRouter, BackgroundTasks, Depends, Request

from app.schemas import LLMRequest, LLMResponse
from app.llm import LLMClient
from app.auth import require_api_key
from app.exceptions import LLMUnavailableError, LLMBadResponseError
from app.services.request_logger import record_in_background


router = APIRouter()
llm_client = LLMClient()


@router.post("/generate", response_model=LLMResponse)
async def generate(
    request: LLMRequest,
    request_context: Request,
    background_tasks: BackgroundTasks,
    api_key_hash: str = Depends(require_api_key),
):
    start_time = time.perf_counter()

    try:
        result = await llm_client.generate(
            prompt=request.prompt,
            temperature=request.temperature,
        )

        latency_ms = int((time.perf_counter() - start_time) * 1000)

    except (LLMUnavailableError, LLMBadResponseError) as exc:
        latency_ms = int((time.perf_counter() - start_time) * 1000)

        await record_in_background(
            request_id=request_context.state.request_id,
            endpoint="/generate",
            api_key_hash=api_key_hash,
            model=llm_client.model,
            prompt=request.prompt,
            status="error",
            error=str(exc),
            latency_ms=latency_ms,
        )

        raise

    background_tasks.add_task(
        record_in_background,
        request_id=request_context.state.request_id,
        endpoint="/generate",
        api_key_hash=api_key_hash,
        model=llm_client.model,
        prompt=request.prompt,
        response=result.text,
        status="ok",
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
        latency_ms=latency_ms,
    )

    return LLMResponse(
        response=result.text,
        model=llm_client.model,
        success=True,
    )
