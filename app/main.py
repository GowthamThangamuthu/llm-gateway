import logging
import time
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import settings
from app.exceptions import LLMBadResponseError, LLMUnavailableError
from app.routers.classify import router as classify_router
from app.routers.generate import router as generate_router
from app.routers.health import router as health_router
from app.routers.requests import router as requests_router
from app.routers.usage import router as usage_router

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s",
)

logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name, debug=settings.debug)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request.state.request_id = request.headers.get("x-request-id", str(uuid4()))

    start = time.perf_counter()

    response = await call_next(request)

    elapsed_ms = int((time.perf_counter() - start) * 1000)

    logger.info(
        "request_id=%s method=%s path=%s status=%s process_time_ms=%s",
        request.state.request_id,
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )

    response.headers["x-request-id"] = request.state.request_id
    response.headers["x-process-time-ms"] = str(elapsed_ms)

    return response


@app.exception_handler(LLMUnavailableError)
async def llm_unavailable_handler(request: Request, exc: LLMUnavailableError):
    logger.exception(
        "request_id=%s - LLM provider unavailable",
        request.state.request_id,
    )

    return JSONResponse(
        status_code=503,
        content={
            "error": {
                "code": "llm_unavailable",
                "message": "LLM service is temporarily unavailable.",
                "request_id": request.state.request_id,
            }
        },
    )


@app.exception_handler(LLMBadResponseError)
async def llm_bad_response_handler(request: Request, exc: LLMBadResponseError):
    logger.exception(
        "request_id=%s - LLM returned an invalid response",
        request.state.request_id,
    )

    return JSONResponse(
        status_code=502,
        content={
            "error": {
                "code": "llm_bad_response",
                "message": "The LLM provider returned an invalid response.",
                "request_id": request.state.request_id,
            }
        },
    )


app.include_router(health_router)
app.include_router(generate_router)
app.include_router(classify_router)
app.include_router(usage_router)
app.include_router(requests_router)
# Docker caching experiment - Day 13
