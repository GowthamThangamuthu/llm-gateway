from datetime import datetime, timezone
from uuid import UUID

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import LLMRequest
from app.repositories.request_history_repository import get_request_history


@pytest.mark.asyncio
async def test_get_request_history_returns_latest_records(
    db_session: AsyncSession,
):
    customer_a = "customer-a"
    customer_b = "customer-b"

    records = [
        LLMRequest(
            id=UUID("00000000-0000-0000-0000-000000000001"),
            request_id="request-1",
            endpoint="/generate",
            api_key_hash=customer_a,
            model="fake-model",
            status="ok",
            created_at=datetime(2026, 12, 18, 10, 0, tzinfo=timezone.utc),
        ),
        LLMRequest(
            id=UUID("00000000-0000-0000-0000-000000000002"),
            request_id="request-2",
            endpoint="/generate",
            api_key_hash=customer_a,
            model="fake-model",
            status="ok",
            created_at=datetime(2026, 12, 19, 10, 0, tzinfo=timezone.utc),
        ),
        LLMRequest(
            id=UUID("00000000-0000-0000-0000-000000000003"),
            request_id="request-3",
            endpoint="/generate",
            api_key_hash=customer_a,
            model="fake-model",
            status="ok",
            created_at=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
        ),
        LLMRequest(
            id=UUID("00000000-0000-0000-0000-000000000004"),
            request_id="request-4",
            endpoint="/generate",
            api_key_hash=customer_b,
            model="fake-model",
            status="ok",
            created_at=datetime(2026, 12, 21, 10, 0, tzinfo=timezone.utc),
        ),
    ]

    db_session.add_all(records)
    await db_session.commit()

    result, has_more = await get_request_history(
        session=db_session,
        api_key_hash=customer_a,
        limit=2,
    )

    assert len(result) == 2
    assert result[0].request_id == "request-3"
    assert result[1].request_id == "request-2"
    assert has_more is True

    # Customer B's record must not be returned.
    assert all(record.api_key_hash == customer_a for record in result)


@pytest.mark.asyncio
async def test_get_request_history_cursor_with_same_timestamp(
    db_session: AsyncSession,
):
    timestamp = datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)

    records = [
        LLMRequest(
            id=UUID(f"00000000-0000-0000-0000-{number:012d}"),
            request_id=f"request-{number}",
            endpoint="/generate",
            api_key_hash="customer-a",
            model="fake-model",
            status="ok",
            created_at=timestamp,
        )
        for number in range(1, 4)
    ]

    db_session.add_all(records)
    await db_session.commit()

    # Fetch first page.
    first_page, has_more = await get_request_history(
        session=db_session,
        api_key_hash="customer-a",
        limit=2,
    )

    assert has_more is True

    assert [record.request_id for record in first_page] == [
        "request-3",
        "request-2",
    ]

    # Use the last record as the cursor.
    last_record = first_page[-1]

    # Fetch the next page.
    second_page, has_more = await get_request_history(
        session=db_session,
        api_key_hash="customer-a",
        limit=2,
        before_created_at=last_record.created_at,
        before_id=last_record.id,
    )

    assert [record.request_id for record in second_page] == ["request-1"]
    assert has_more is False
