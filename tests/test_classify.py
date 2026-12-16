import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from app.llm import LLMClient

from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from app.exceptions import LLMBadResponseError

from app.main import app
from app.schemas import ClassifyResponse

client = TestClient(app)


@patch(
    "app.routers.classify.llm_client.classify",
    new_callable=AsyncMock,
)
def test_classify_happy_path(mock_classify):
    mock_classify.return_value = ClassifyResponse(
        label="incident",
        confidence=0.95,
        reason="Database connection failed",
    )

    response = client.post(
        "/classify",
        headers={"X-API-Key": "client-key-123"},
        json={"text": "Database connection failed"},
    )

    assert response.status_code == 200
    assert response.json()["label"] == "incident"
    assert response.json()["confidence"] == 0.95
    assert response.json()["reason"] == "Database connection failed"

    mock_classify.assert_awaited_once_with("Database connection failed")


def test_classify_retries_after_invalid_response():
    client = LLMClient.__new__(LLMClient)

    mock_generate = AsyncMock(
        side_effect=[
            SimpleNamespace(
                text='{"label":"complaint","confidence":0.9,"reason":"Invalid label"}'
            ),
            SimpleNamespace(
                text='{"label":"incident","confidence":0.95,"reason":"Database failure"}'
            ),
        ]
    )

    client.async_client = SimpleNamespace(
        models=SimpleNamespace(generate_content=mock_generate)
    )
    client.model = "test-model"

    result = asyncio.run(client.classify("Database connection failed"))

    assert result.label == "incident"
    assert result.confidence == 0.95
    assert mock_generate.await_count == 2




@patch(
    "app.routers.classify.llm_client.classify",
    new_callable=AsyncMock,
)
def test_classify_llm_failure(mock_classify):
    mock_classify.side_effect = LLMBadResponseError("Sensitive provider error details")

    response = client.post(
        "/classify",
        headers={"X-API-Key": "client-key-123"},
        json={"text": "Database connection failed"},
    )

    assert response.status_code == 502

    body = response.json()["error"]

    assert body["code"] == "llm_bad_response"
    assert body["message"] == ("The LLM provider returned an invalid response.")
    assert body["request_id"] == response.headers["x-request-id"]

    assert "Sensitive provider error details" not in response.text
