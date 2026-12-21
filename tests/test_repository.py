import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import LLMRequest
from app.repositories.request_repository import save_request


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
    db_session.expunge(record1)

    with pytest.raises(IntegrityError):
        await save_request(db_session, record2)

    result = await db_session.execute(
        select(LLMRequest).where(LLMRequest.request_id == "request-1")
    )

    saved_record = result.scalar_one()

    assert saved_record.request_id == "request-1"
