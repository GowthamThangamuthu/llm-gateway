from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_missing_api_key():
    response = client.post(
        "/classify",
        json={"text": "Database connection failed"},
    )

    assert response.status_code == 422


def test_invalid_api_key():
    response = client.post(
        "/classify",
        json={"text": "Database connection failed"},
        headers={"X-API-Key": "wrong-key"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid API key"


def test_health_does_not_require_api_key():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_response_includes_request_id():
    custom_request_id = "test-request-123"

    response = client.get(
        "/health",
        headers={"x-request-id": custom_request_id},
    )

    assert response.status_code == 200
    assert response.headers["x-request-id"] == custom_request_id
