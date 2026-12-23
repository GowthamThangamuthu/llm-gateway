import hashlib
from collections.abc import AsyncIterator

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import settings
from app.main import app
from app.models import Base, LLMRequest
from app.routers import generate as generate_router
from app.services.request_logger import record

DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    engine = create_async_engine(DATABASE_URL)

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    TestSessionLocal = async_sessionmaker(
        engine,
        expire_on_commit=False,
    )

    try:
        async with TestSessionLocal() as session:
            yield session
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_record_successful_request(db_session: AsyncSession):
    await record(
        db_session,
        request_id="success-123",
        endpoint="/generate",
        api_key_hash="test-hash",
        model="gemini-2.5-flash",
        prompt="Explain Python",
        response="Python is a programming language",
        status="ok",
    )

    result = await db_session.execute(
        select(LLMRequest).where(LLMRequest.request_id == "success-123")
    )

    saved_record = result.scalar_one()

    assert saved_record.status == "ok"
    assert saved_record.response == "Python is a programming language"
    assert saved_record.error is None


@pytest.mark.asyncio
async def test_record_failed_request(db_session: AsyncSession):
    await record(
        db_session,
        request_id="failure-123",
        endpoint="/generate",
        api_key_hash="test-hash",
        model="gemini-2.5-flash",
        prompt="Explain Python",
        status="error",
        error="Gemini provider unavailable",
    )

    result = await db_session.execute(
        select(LLMRequest).where(LLMRequest.request_id == "failure-123")
    )

    saved_record = result.scalar_one()

    assert saved_record.status == "error"
    assert saved_record.response is None
    assert saved_record.error == "Gemini provider unavailable"


@pytest.mark.asyncio
async def test_prompt_is_stored_when_logging_enabled(
    db_session: AsyncSession,
    monkeypatch,
):
    monkeypatch.setattr(settings, "log_prompts", True)

    prompt = "Explain Python generators"

    await record(
        db_session,
        request_id="privacy-enabled-123",
        endpoint="/generate",
        api_key_hash="test-hash",
        model="gemini-2.5-flash",
        prompt=prompt,
    )

    result = await db_session.execute(
        select(LLMRequest).where(LLMRequest.request_id == "privacy-enabled-123")
    )

    saved_record = result.scalar_one()

    assert saved_record.prompt == prompt
    assert saved_record.prompt_hash is None
    assert saved_record.prompt_length is None


@pytest.mark.asyncio
async def test_prompt_is_hashed_when_logging_disabled(
    db_session: AsyncSession,
    monkeypatch,
):
    monkeypatch.setattr(settings, "log_prompts", False)

    prompt = "Explain Python generators"

    expected_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()

    await record(
        db_session,
        request_id="privacy-disabled-123",
        endpoint="/generate",
        api_key_hash="test-hash",
        model="gemini-2.5-flash",
        prompt=prompt,
    )

    result = await db_session.execute(
        select(LLMRequest).where(LLMRequest.request_id == "privacy-disabled-123")
    )

    saved_record = result.scalar_one()

    assert saved_record.prompt is None
    assert saved_record.prompt_hash == expected_hash
    assert saved_record.prompt_length == len(prompt)


class FakeStreamingLLMClient:
    model = "fake-model"

    async def stream_generate(self, prompt, temperature, usage):
        yield "Python "
        yield "is "
        yield "awesome."

        usage["input_tokens"] = 10
        usage["output_tokens"] = 5
        usage["total_tokens"] = 15
        usage["latency_ms"] = 100


@pytest.mark.asyncio
async def test_stream_success_is_saved_to_database(
    db_session: AsyncSession,
    monkeypatch,
):
    fake_client = FakeStreamingLLMClient()

    monkeypatch.setattr(
        generate_router,
        "llm_client",
        fake_client,
    )

    async def record_using_test_session(**kwargs):
        await record(db_session, **kwargs)

    monkeypatch.setattr(
        generate_router,
        "record_in_background",
        record_using_test_session,
    )

    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/generate/stream",
            headers={"X-API-Key": "client-key-123"},
            json={
                "prompt": "Explain Python generators",
                "temperature": 0.7,
            },
        )

    assert response.status_code == 200

    request_id = response.headers["x-request-id"]

    result = await db_session.execute(
        select(LLMRequest).where(LLMRequest.request_id == request_id)
    )

    saved_record = result.scalar_one()

    assert saved_record.endpoint == "/generate/stream"
    assert saved_record.status == "ok"
    assert saved_record.model == "fake-model"

    assert saved_record.response == "Python is awesome."
    assert saved_record.input_tokens == 10
    assert saved_record.output_tokens == 5
    assert saved_record.latency_ms == 100


from app.exceptions import LLMUnavailableError


class FakeFailingStreamingLLMClient:
    model = "fake-model"

    async def stream_generate(self, prompt, temperature, usage):
        yield "Python "
        yield "is "

        raise LLMUnavailableError("Simulated Gemini failure")


@pytest.mark.asyncio
async def test_stream_failure_is_saved_to_database(
    db_session: AsyncSession,
    monkeypatch,
):
    fake_client = FakeFailingStreamingLLMClient()

    monkeypatch.setattr(
        generate_router,
        "llm_client",
        fake_client,
    )

    async def record_using_test_session(**kwargs):
        await record(db_session, **kwargs)

    monkeypatch.setattr(
        generate_router,
        "record_in_background",
        record_using_test_session,
    )

    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/generate/stream",
            headers={"X-API-Key": "client-key-123"},
            json={
                "prompt": "Explain Python generators",
                "temperature": 0.7,
            },
        )

    assert response.status_code == 200
    assert "event: error" in response.text

    request_id = response.headers["x-request-id"]

    result = await db_session.execute(
        select(LLMRequest).where(LLMRequest.request_id == request_id)
    )

    saved_record = result.scalar_one()

    assert saved_record.endpoint == "/generate/stream"
    assert saved_record.status == "error"
    assert saved_record.model == "fake-model"

    assert saved_record.response == "Python is "
    assert saved_record.error == "Simulated Gemini failure"
