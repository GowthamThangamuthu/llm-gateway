import hashlib
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import settings
from app.models import Base, LLMRequest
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
