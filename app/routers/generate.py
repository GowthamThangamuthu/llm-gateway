import asyncio
import json
import logging
import time

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from fastapi.responses import StreamingResponse

from app.auth import require_api_key
from app.exceptions import LLMBadResponseError, LLMUnavailableError
from app.llm import LLMClient
from app.schemas import LLMRequest, LLMResponse
from app.services.request_logger import record_in_background

router = APIRouter()
llm_client = LLMClient()
logger = logging.getLogger(__name__)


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


@router.post("/generate/stream")
async def generate_stream(
    request: LLMRequest,
    request_context: Request,
    api_key_hash: str = Depends(require_api_key),
):
    usage = {
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "latency_ms": 0,
    }

    # Capture request ID before streaming starts.
    request_id = request_context.state.request_id

    async def event_gen():
        parts = []

        status = "error"
        error_message = None

        try:
            # Prevent a stream from running indefinitely.
            async with asyncio.timeout(30):
                async for token in llm_client.stream_generate(
                    prompt=request.prompt,
                    temperature=request.temperature,
                    usage=usage,
                ):
                    parts.append(token)

                    yield (f"data: {json.dumps({'token': token})}\n\n")

            # Generation completed successfully.
            status = "ok"

            yield (f"event: done\ndata: {json.dumps(usage)}\n\n")

        except asyncio.CancelledError:
            # Client disconnected or streaming task was cancelled.
            status = "cancelled"
            error_message = "Client disconnected"

            logger.warning(
                "Streaming cancelled. request_id=%s",
                request_id,
            )

            raise

        except TimeoutError:
            error_message = "Stream timed out"

            logger.warning(
                "Streaming timed out. request_id=%s",
                request_id,
            )

            yield (f"event: error\ndata: {json.dumps({'message': error_message})}\n\n")

        except (LLMUnavailableError, LLMBadResponseError) as exc:
            error_message = str(exc)

            # Log the actual exception and traceback.
            logger.exception(
                "LLM streaming failed. request_id=%s",
                request_id,
            )

            yield (
                f"event: error\ndata: {json.dumps({'message': 'Stream failed'})}\n\n"
            )

        except Exception as exc:
            error_message = "Unexpected streaming error"

            logger.exception(
                "Unexpected error during LLM streaming. request_id=%s",
                request_id,
            )

            yield (f"event: error\ndata: {json.dumps({'message': error_message})}\n\n")

        finally:
            full_response = "".join(parts)

            await record_in_background(
                request_id=request_id,
                endpoint="/generate/stream",
                api_key_hash=api_key_hash,
                model=llm_client.model,
                prompt=request.prompt,
                response=full_response or None,
                status=status,
                error=error_message,
                input_tokens=usage["input_tokens"],
                output_tokens=usage["output_tokens"],
                latency_ms=usage["latency_ms"],
            )

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Request-ID": request_id,
        },
    )
