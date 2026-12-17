from collections.abc import AsyncIterator

import pytest
import pytest_asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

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
