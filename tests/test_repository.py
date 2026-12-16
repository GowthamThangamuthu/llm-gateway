import pytest
import pytest_asyncio
import uuid

from sqlalchemy.ext.asyncio import (
    async_sessionmaker,
    create_async_engine,
)
from collections.abc import AsyncIterator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.models import LLMRequest, Base
from app.repositories.request_repository import save_request
from sqlalchemy.ext.asyncio import AsyncSession

DATABASE_URL = "sqlite+aiosqlite:///:memory:"

engine = create_async_engine(DATABASE_URL)

TestSessionLocal = async_sessionmaker(
    engine,
    expire_on_commit=False,
)


async def setup_database():
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)


@pytest_asyncio.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    await setup_database()

    try:
        async with TestSessionLocal() as session:
            yield session
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_save_request(db_session: AsyncSession):
    record = LLMRequest(
        request_id="test-request-123",
        endpoint="/generate",
        api_key_hash="test-hash",
        model="gemini-2.5-flash",
        prompt="Explain Python async",
        response="Async allows non-blocking operations.",
        status="ok",
    )

    await save_request(db_session, record)

    result = await db_session.execute(
        select(LLMRequest).where(LLMRequest.request_id == "test-request-123")
    )

    saved_record = result.scalar_one()

    assert saved_record.request_id == "test-request-123"
    assert saved_record.prompt == "Explain Python async"
    assert saved_record.response == "Async allows non-blocking operations."
    assert saved_record.id is not None
    assert isinstance(saved_record.id, uuid.UUID)


@pytest.mark.asyncio
async def test_save_request_default_values(db_session: AsyncSession):
    record = LLMRequest(
        request_id="test-request-456",
        endpoint="/generate",
        api_key_hash="test-hash",
        model="gemini-2.5-flash",
        prompt="Explain SQLAlchemy",
        status="ok",
    )

    await save_request(db_session, record)

    result = await db_session.execute(
        select(LLMRequest).where(LLMRequest.request_id == "test-request-456")
    )

    saved_record = result.scalar_one()

    assert saved_record.input_tokens == 0
    assert saved_record.output_tokens == 0
    assert saved_record.latency_ms == 0
    assert saved_record.cost_usd == 0


@pytest.mark.asyncio
async def test_save_request_rollback(db_session: AsyncSession):
    duplicate_id = uuid.uuid4()

    record1 = LLMRequest(
        id=duplicate_id,
        request_id="request-1",
        endpoint="/generate",
        api_key_hash="test-hash",
        model="gemini-2.5-flash",
        prompt="First request",
        status="ok",
    )

    record2 = LLMRequest(
        id=duplicate_id,
        request_id="request-2",
        endpoint="/generate",
        api_key_hash="test-hash",
        model="gemini-2.5-flash",
        prompt="Second request",
        status="ok",
    )
    await save_request(db_session, record1)

    with pytest.raises(IntegrityError):
        await save_request(db_session, record2)

    result = await db_session.execute(
        select(LLMRequest).where(LLMRequest.request_id == "request-1")
    )

    saved_record = result.scalar_one()
    assert saved_record.request_id == "request-1"
