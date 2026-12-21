import pytest
import asyncio
from fastapi.testclient import TestClient
import hashlib
from decimal import Decimal

import httpx
from app.models import LLMRequest
from app.main import app
from app.db import get_session
from decimal import Decimal
from app.models import LLMRequest

API_HEADERS = {"X-API-Key": "client-key-123"}

client = TestClient(app)


@pytest.fixture
def override_db_session(db_session):
    async def _get_test_session():
        yield db_session

    app.dependency_overrides[get_session] = _get_test_session

    yield

    app.dependency_overrides.clear()


def test_usage_success(override_db_session):
    response = client.get(
        "/usage?days=7",
        headers=API_HEADERS,
    )

    assert response.status_code == 200

    body = response.json()

    assert body["total_requests"] == 0
    assert body["successful_requests"] == 0
    assert body["failed_requests"] == 0
    assert body["total_input_tokens"] == 0
    assert body["total_output_tokens"] == 0
    assert body["total_estimated_cost_usd"] == 0
    assert body["average_latency_ms"] == 0


def test_usage_missing_api_key(override_db_session):
    response = client.get("/usage?days=7")

    assert response.status_code == 422


def test_usage_invalid_api_key(override_db_session):
    response = client.get(
        "/usage?days=7",
        headers={"X-API-Key": "wrong-api-key"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid API key"


@pytest.mark.asyncio
async def test_usage_tenant_isolation(override_db_session, db_session):
    # Hash of the API key used in the HTTP request.
    customer_a_hash = hashlib.sha256("client-key-123".encode()).hexdigest()

    customer_b_hash = hashlib.sha256("another-customer-key".encode()).hexdigest()

    records = [
        LLMRequest(
            request_id="customer-a-1",
            endpoint="/generate",
            api_key_hash=customer_a_hash,
            model="fake-model",
            status="ok",
            input_tokens=100,
            output_tokens=200,
            latency_ms=300,
            cost_usd=Decimal("0.000500"),
        ),
        LLMRequest(
            request_id="customer-b-1",
            endpoint="/generate",
            api_key_hash=customer_b_hash,
            model="fake-model",
            status="ok",
            input_tokens=500,
            output_tokens=600,
            latency_ms=400,
            cost_usd=Decimal("0.001500"),
        ),
    ]

    db_session.add_all(records)
    await db_session.commit()

    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as async_client:
        response = await async_client.get(
            "/usage?days=7",
            headers=API_HEADERS,
        )

    assert response.status_code == 200

    body = response.json()

    # Only Customer A's usage should be returned.
    assert body["total_requests"] == 1
    assert body["successful_requests"] == 1
    assert body["failed_requests"] == 0
    assert body["total_input_tokens"] == 100
    assert body["total_output_tokens"] == 200
    assert body["total_estimated_cost_usd"] == 0.0005
    assert body["average_latency_ms"] == 300
