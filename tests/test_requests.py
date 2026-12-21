import hashlib
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import httpx
import pytest

from app.db import get_session
from app.main import app
from app.models import LLMRequest

API_HEADERS = {"X-API-Key": "client-key-123"}


@pytest.fixture
def override_db_session(db_session):
    async def _get_test_session():
        yield db_session

    app.dependency_overrides[get_session] = _get_test_session
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def customer_records(db_session):
    async def _create_records():
        api_key_hash = hashlib.sha256("client-key-123".encode()).hexdigest()

        records = [
            LLMRequest(
                id=UUID(f"00000000-0000-0000-0000-{number:012d}"),
                request_id=f"request-{number}",
                endpoint="/generate",
                api_key_hash=api_key_hash,
                model="fake-model",
                status="ok",
                input_tokens=100,
                output_tokens=200,
                latency_ms=300,
                cost_usd=Decimal("0.000500"),
                created_at=datetime(
                    2026,
                    12,
                    18 + number,
                    10,
                    0,
                    tzinfo=timezone.utc,
                ),
            )
            for number in range(1, 4)
        ]

        db_session.add_all(records)
        await db_session.commit()

    return _create_records


@pytest.mark.asyncio
async def test_get_requests_first_page(
    override_db_session,
    customer_records,
):
    await customer_records()

    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as async_client:
        response = await async_client.get(
            "/requests?limit=2",
            headers=API_HEADERS,
        )

    assert response.status_code == 200

    body = response.json()

    assert len(body["items"]) == 2
    assert body["items"][0]["request_id"] == "request-3"
    assert body["items"][1]["request_id"] == "request-2"
    assert body["next_cursor"] is not None


@pytest.mark.asyncio
async def test_get_requests_next_page(
    override_db_session,
    customer_records,
):
    await customer_records()

    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as async_client:
        # Fetch first page
        first_response = await async_client.get(
            "/requests?limit=2",
            headers=API_HEADERS,
        )

        assert first_response.status_code == 200

        first_page = first_response.json()

        cursor = first_page["next_cursor"]

        assert cursor is not None

        # Fetch second page using the cursor
        second_response = await async_client.get(
            "/requests",
            params={
                "limit": 2,
                "cursor": cursor,
            },
            headers=API_HEADERS,
        )

    assert second_response.status_code == 200

    second_page = second_response.json()

    assert len(second_page["items"]) == 1
    assert second_page["items"][0]["request_id"] == "request-1"
    assert second_page["next_cursor"] is None


@pytest.mark.asyncio
async def test_get_requests_invalid_cursor(override_db_session):
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as async_client:
        response = await async_client.get(
            "/requests",
            params={"cursor": "invalid-cursor"},
            headers=API_HEADERS,
        )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid pagination cursor"


@pytest.mark.asyncio
async def test_get_requests_missing_api_key(override_db_session):
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as async_client:
        response = await async_client.get("/requests")

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_requests_invalid_api_key(override_db_session):
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as async_client:
        response = await async_client.get(
            "/requests",
            headers={"X-API-Key": "wrong-key"},
        )

    assert response.status_code == 401
