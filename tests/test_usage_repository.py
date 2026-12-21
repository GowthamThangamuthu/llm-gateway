from decimal import Decimal

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import LLMRequest
from app.repositories.request_repository import save_request
from app.repositories.usage_repository import get_usage_summary


@pytest.mark.asyncio
async def test_get_usage_summary_aggregation(
    db_session: AsyncSession,
):
    records = [
        LLMRequest(
            request_id="usage-1",
            endpoint="/generate",
            api_key_hash="customer-a",
            model="gemini-3.5-flash-lite",
            prompt="First prompt",
            status="ok",
            input_tokens=100,
            output_tokens=200,
            latency_ms=300,
            cost_usd=Decimal("0.000500"),
        ),
        LLMRequest(
            request_id="usage-2",
            endpoint="/generate",
            api_key_hash="customer-a",
            model="gemini-3.5-flash-lite",
            prompt="Second prompt",
            status="ok",
            input_tokens=150,
            output_tokens=250,
            latency_ms=400,
            cost_usd=Decimal("0.001000"),
        ),
        LLMRequest(
            request_id="usage-3",
            endpoint="/generate",
            api_key_hash="customer-a",
            model="gemini-3.5-flash-lite",
            prompt="Third prompt",
            status="error",
            input_tokens=0,
            output_tokens=0,
            latency_ms=500,
            cost_usd=Decimal("0.000000"),
        ),
    ]

    for record in records:
        await save_request(db_session, record)

    result = await get_usage_summary(
        session=db_session,
        api_key_hash="customer-a",
        days=7,
    )

    assert result["total_requests"] == 3
    assert result["successful_requests"] == 2
    assert result["failed_requests"] == 1
    assert result["total_input_tokens"] == 250
    assert result["total_output_tokens"] == 450
    assert result["total_estimated_cost_usd"] == Decimal("0.001500")
    assert result["average_latency_ms"] == 400


@pytest.mark.asyncio
async def test_usage_summary_tenant_isolation(
    db_session: AsyncSession,
):
    records = [
        LLMRequest(
            request_id="customer-a-1",
            endpoint="/generate",
            api_key_hash="customer-a",
            model="gemini-3.5-flash-lite",
            prompt="Customer A request 1",
            status="ok",
            input_tokens=100,
            output_tokens=200,
            latency_ms=300,
        ),
        LLMRequest(
            request_id="customer-a-2",
            endpoint="/generate",
            api_key_hash="customer-a",
            model="gemini-3.5-flash-lite",
            prompt="Customer A request 2",
            status="ok",
            input_tokens=150,
            output_tokens=250,
            latency_ms=400,
        ),
        LLMRequest(
            request_id="customer-b-1",
            endpoint="/generate",
            api_key_hash="customer-b",
            model="gemini-3.5-flash-lite",
            prompt="Customer B request 1",
            status="ok",
            input_tokens=500,
            output_tokens=600,
            latency_ms=200,
        ),
        LLMRequest(
            request_id="customer-b-2",
            endpoint="/generate",
            api_key_hash="customer-b",
            model="gemini-3.5-flash-lite",
            prompt="Customer B request 2",
            status="ok",
            input_tokens=700,
            output_tokens=800,
            latency_ms=250,
        ),
        LLMRequest(
            request_id="customer-b-3",
            endpoint="/generate",
            api_key_hash="customer-b",
            model="gemini-3.5-flash-lite",
            prompt="Customer B request 3",
            status="error",
            input_tokens=0,
            output_tokens=0,
            latency_ms=500,
        ),
    ]

    for record in records:
        await save_request(db_session, record)

    result = await get_usage_summary(
        session=db_session,
        api_key_hash="customer-a",
        days=7,
    )

    assert result["total_requests"] == 2
    assert result["successful_requests"] == 2
    assert result["failed_requests"] == 0
    assert result["total_input_tokens"] == 250
    assert result["total_output_tokens"] == 450


@pytest.mark.asyncio
async def test_get_usage_summary_with_no_records(db_session: AsyncSession):
    result = await get_usage_summary(
        session=db_session,
        api_key_hash="customer-new",
        days=7,
    )

    assert result["total_requests"] == 0
    assert result["successful_requests"] == 0
    assert result["failed_requests"] == 0
    assert result["total_input_tokens"] == 0
    assert result["total_output_tokens"] == 0
    assert result["total_estimated_cost_usd"] == 0
    assert result["average_latency_ms"] == 0
