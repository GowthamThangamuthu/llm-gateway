from fastapi.testclient import TestClient

from app.main import app
from app.routers import generate as generate_router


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
        raise Exception("Simulated Gemini failure")


client = TestClient(app)


def test_generate_success(monkeypatch):
    monkeypatch.setattr(generate_router, "llm_client", FakeLLMClient())

    response = client.post(
        "/generate", json={"prompt": "Explain Python generators", "temperature": 0.7}
    )

    assert response.status_code == 200
    assert response.json()["response"] == "This is a fake LLM response."
    assert response.json()["model"] == "fake-model"
    assert response.json()["success"] is True


def test_generate_invalid_request():
    response = client.post("/generate", json={"prompt": "", "temperature": 3.0})

    assert response.status_code == 422


def test_generate_llm_failure(monkeypatch):
    monkeypatch.setattr(generate_router, "llm_client", FakeFailingLLMClient())

    response = client.post(
        "/generate", json={"prompt": "Explain Python generators", "temperature": 0.7}
    )

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "LLM service is temporarily unavailable. Please try again later."
    )


def test_generate_default_temperature(monkeypatch):
    fake_client = FakeLLMClient()

    monkeypatch.setattr(generate_router, "llm_client", fake_client)

    response = client.post("/generate", json={"prompt": "Explain Python generators"})

    assert response.status_code == 200
    assert fake_client.received_temperature == 0.7


def test_generate_forwards_prompt(monkeypatch):
    fake_client = FakeLLMClient()

    monkeypatch.setattr(generate_router, "llm_client", fake_client)

    prompt = "Explain Python decorators"

    response = client.post("/generate", json={"prompt": prompt})

    assert response.status_code == 200
    assert fake_client.received_prompt == prompt
