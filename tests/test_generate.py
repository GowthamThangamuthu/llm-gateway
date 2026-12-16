from app.db import get_session
from fastapi.testclient import TestClient

from app.main import app
from app.routers import generate as generate_router
from app.exceptions import LLMUnavailableError

API_HEADERS = {"X-API-Key": "client-key-123"}


class FakeLLMClient:
    model = "fake-model"

    def __init__(self):
        self.received_temperature = None
        self.received_prompt = None

    async def generate(self, prompt, temperature=0.7):
        self.received_prompt = prompt
        self.received_temperature = temperature
        return "This is a fake LLM response."


class FakeFailingLLMClient:
    model = "fake-model"

    async def generate(self, prompt, temperature=0.7):
        raise LLMUnavailableError("Simulated Gemini failure")


class FakeSession:
    def add(self, record):
        pass

    async def commit(self):
        pass

    async def rollback(self):
        pass


async def override_get_session():
    yield FakeSession()


app.dependency_overrides[get_session] = override_get_session

client = TestClient(app)


def test_generate_success(monkeypatch):
    monkeypatch.setattr(generate_router, "llm_client", FakeLLMClient())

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


def test_generate_invalid_request():
    response = client.post(
        "/generate",
        headers=API_HEADERS,
        json={"prompt": "", "temperature": 3.0},
    )

    assert response.status_code == 422


def test_generate_llm_failure(monkeypatch):
    monkeypatch.setattr(generate_router, "llm_client", FakeFailingLLMClient())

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
    assert body["message"] == ("LLM service is temporarily unavailable.")

    assert body["request_id"] == response.headers["x-request-id"]
    assert "Simulated Gemini failure" not in response.text


def test_generate_default_temperature(monkeypatch):
    fake_client = FakeLLMClient()

    monkeypatch.setattr(generate_router, "llm_client", fake_client)

    response = client.post(
        "/generate",
        headers=API_HEADERS,
        json={"prompt": "Explain Python generators"},
    )

    assert response.status_code == 200
    assert fake_client.received_temperature == 0.7


def test_generate_forwards_prompt(monkeypatch):
    fake_client = FakeLLMClient()

    monkeypatch.setattr(generate_router, "llm_client", fake_client)

    prompt = "Explain Python decorators"

    response = client.post(
        "/generate",
        headers=API_HEADERS,
        json={"prompt": prompt},
    )

    assert response.status_code == 200
    assert fake_client.received_prompt == prompt
