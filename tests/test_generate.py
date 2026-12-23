import pytest
from fastapi.testclient import TestClient

from app.exceptions import LLMUnavailableError
from app.main import app
from app.routers import generate as generate_router
from app.schemas import GenerateResult

API_HEADERS = {"X-API-Key": "client-key-123"}

saved_records = []


class FakeLLMClient:
    model = "fake-model"

    def __init__(self):
        self.received_temperature = None
        self.received_prompt = None

    async def generate(self, prompt, temperature=0.7):
        self.received_prompt = prompt
        self.received_temperature = temperature

        return GenerateResult(
            text="This is a fake LLM response.",
            input_tokens=120,
            output_tokens=250,
        )


class FakeStreamingLLMClient:
    model = "fake-model"

    def __init__(self):
        self.received_prompt = None
        self.received_temperature = None

    async def stream_generate(self, prompt, temperature, usage):
        self.received_prompt = prompt
        self.received_temperature = temperature

        yield "Python "
        yield "is "
        yield "awesome."

        # Simulate usage metadata arriving at the end.
        usage["input_tokens"] = 10
        usage["output_tokens"] = 5
        usage["total_tokens"] = 15
        usage["latency_ms"] = 100


class FakeFailingLLMClient:
    model = "fake-model"

    async def generate(self, prompt, temperature=0.7):
        raise LLMUnavailableError("Simulated Gemini failure")


class FakeFailingStreamingLLMClient:
    model = "fake-model"

    async def stream_generate(self, prompt, temperature, usage):
        yield "Python "
        yield "is "

        raise LLMUnavailableError("Simulated Gemini failure")


async def fake_record_in_background(**kwargs):
    saved_records.append(kwargs)


@pytest.fixture(autouse=True)
def mock_background_logger(monkeypatch):
    saved_records.clear()

    monkeypatch.setattr(
        generate_router,
        "record_in_background",
        fake_record_in_background,
    )


client = TestClient(app)


def test_generate_success(monkeypatch):
    monkeypatch.setattr(
        generate_router,
        "llm_client",
        FakeLLMClient(),
    )

    response = client.post(
        "/generate",
        headers=API_HEADERS,
        json={
            "prompt": "Explain Python generators",
            "temperature": 0.7,
        },
    )

    assert response.status_code == 200
    assert response.json()["response"] == "This is a fake LLM response."
    assert response.json()["model"] == "fake-model"
    assert response.json()["success"] is True

    assert len(saved_records) == 1

    saved_record = saved_records[0]

    assert saved_record["endpoint"] == "/generate"
    assert saved_record["model"] == "fake-model"
    assert saved_record["prompt"] == "Explain Python generators"
    assert saved_record["response"] == "This is a fake LLM response."
    assert saved_record["status"] == "ok"
    assert saved_record.get("error") is None
    assert saved_record["request_id"] is not None
    assert saved_record["api_key_hash"] is not None

    # Token usage assertions
    assert saved_record["input_tokens"] == 120
    assert saved_record["output_tokens"] == 250

    # Latency assertion
    assert saved_record["latency_ms"] >= 0


def test_generate_invalid_request():
    response = client.post(
        "/generate",
        headers=API_HEADERS,
        json={
            "prompt": "",
            "temperature": 3.0,
        },
    )

    assert response.status_code == 422
    assert len(saved_records) == 0


def test_generate_llm_failure(monkeypatch):
    monkeypatch.setattr(
        generate_router,
        "llm_client",
        FakeFailingLLMClient(),
    )

    response = client.post(
        "/generate",
        headers=API_HEADERS,
        json={
            "prompt": "Explain Python generators",
            "temperature": 0.7,
        },
    )

    assert response.status_code == 503

    body = response.json()["error"]

    assert body["code"] == "llm_unavailable"
    assert body["message"] == "LLM service is temporarily unavailable."

    assert body["request_id"] == response.headers["x-request-id"]
    assert "Simulated Gemini failure" not in response.text

    assert len(saved_records) == 1

    saved_record = saved_records[0]

    assert saved_record["endpoint"] == "/generate"
    assert saved_record["model"] == "fake-model"
    assert saved_record["prompt"] == "Explain Python generators"
    assert saved_record.get("response") is None
    assert saved_record["status"] == "error"
    assert saved_record["error"] == "Simulated Gemini failure"

    # Failed requests don't have token usage metadata here.
    assert saved_record["latency_ms"] >= 0


def test_generate_default_temperature(monkeypatch):
    fake_client = FakeLLMClient()

    monkeypatch.setattr(
        generate_router,
        "llm_client",
        fake_client,
    )

    response = client.post(
        "/generate",
        headers=API_HEADERS,
        json={"prompt": "Explain Python generators"},
    )

    assert response.status_code == 200
    assert fake_client.received_temperature == 0.7


def test_generate_forwards_prompt(monkeypatch):
    fake_client = FakeLLMClient()

    monkeypatch.setattr(
        generate_router,
        "llm_client",
        fake_client,
    )

    prompt = "Explain Python decorators"

    response = client.post(
        "/generate",
        headers=API_HEADERS,
        json={"prompt": prompt},
    )

    assert response.status_code == 200
    assert fake_client.received_prompt == prompt


def test_generate_stream_success(monkeypatch):
    fake_client = FakeStreamingLLMClient()

    monkeypatch.setattr(
        generate_router,
        "llm_client",
        fake_client,
    )

    with client.stream(
        "POST",
        "/generate/stream",
        headers=API_HEADERS,
        json={
            "prompt": "Explain Python generators",
            "temperature": 0.7,
        },
    ) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")

        body = "".join(response.iter_text())

    # Verify all three chunks were sent.
    assert 'data: {"token": "Python "}' in body
    assert 'data: {"token": "is "}' in body
    assert 'data: {"token": "awesome."}' in body

    # Verify the final done event.
    assert "event: done" in body
    assert '"input_tokens": 10' in body
    assert '"output_tokens": 5' in body

    # Verify request was forwarded correctly.
    assert fake_client.received_prompt == "Explain Python generators"
    assert fake_client.received_temperature == 0.7


def test_generate_stream_requires_api_key():
    response = client.post(
        "/generate/stream",
        json={
            "prompt": "Explain Python generators",
            "temperature": 0.7,
        },
    )

    assert response.status_code == 422


def test_generate_stream_logs_successful_request(monkeypatch):
    fake_client = FakeStreamingLLMClient()

    monkeypatch.setattr(
        generate_router,
        "llm_client",
        fake_client,
    )

    with client.stream(
        "POST",
        "/generate/stream",
        headers=API_HEADERS,
        json={
            "prompt": "Explain Python generators",
            "temperature": 0.7,
        },
    ) as response:
        # Consume the stream so the generator completes.
        list(response.iter_text())

    assert response.status_code == 200

    assert len(saved_records) == 1

    saved_record = saved_records[0]

    assert saved_record["endpoint"] == "/generate/stream"
    assert saved_record["status"] == "ok"

    assert saved_record["response"] == "Python is awesome."
    assert saved_record["prompt"] == "Explain Python generators"

    assert saved_record["input_tokens"] == 10
    assert saved_record["output_tokens"] == 5
    assert saved_record["latency_ms"] == 100


def test_generate_stream_logs_failed_request(monkeypatch):
    fake_client = FakeFailingStreamingLLMClient()

    monkeypatch.setattr(
        generate_router,
        "llm_client",
        fake_client,
    )

    with client.stream(
        "POST",
        "/generate/stream",
        headers=API_HEADERS,
        json={
            "prompt": "Explain Python generators",
            "temperature": 0.7,
        },
    ) as response:
        body = "".join(response.iter_text())

    assert response.status_code == 200

    assert "event: error" in body
    assert "Stream failed" in body

    assert len(saved_records) == 1

    saved_record = saved_records[0]

    assert saved_record["endpoint"] == "/generate/stream"
    assert saved_record["status"] == "error"
    assert saved_record["response"] == "Python is "
    assert saved_record["error"] == "Simulated Gemini failure"
