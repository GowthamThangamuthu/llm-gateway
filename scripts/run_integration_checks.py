import os
import sys
import time

import httpx
from dotenv import load_dotenv

# Load API keys from the local .env file.
load_dotenv()

BASE_URL = "http://localhost:8000"

# Read the first configured API key without printing it.
configured_keys = os.getenv("GATEWAY_API_KEYS", "")
api_keys = [key.strip() for key in configured_keys.split(",") if key.strip()]

if not api_keys:
    print("ERROR: No API key found in GATEWAY_API_KEYS.")
    sys.exit(1)

VALID_API_KEY = api_keys[0]
INVALID_API_KEY = "invalid-integration-test-key"


def check_health(client: httpx.Client):
    response = client.get(f"{BASE_URL}/health")

    assert response.status_code == 200, response.text
    assert response.json() == {"status": "healthy"}

    print("PASS: Health endpoint is working.")


def check_valid_generate_request(client: httpx.Client):
    response = client.post(
        f"{BASE_URL}/generate",
        headers={"X-API-Key": VALID_API_KEY},
        json={
            "prompt": "Reply with exactly: Integration test successful",
            "temperature": 0.0,
        },
    )

    assert response.status_code == 200, response.text

    request_id = response.headers.get("x-request-id")
    assert request_id, "Missing X-Request-ID response header."

    print("PASS: Valid API key generated a response.")

    # Database logging runs as a background task.
    # Poll request history until the record becomes available.
    matching_record = False

    for attempt in range(10):
        history_response = client.get(
            f"{BASE_URL}/requests",
            headers={"X-API-Key": VALID_API_KEY},
        )

        assert history_response.status_code == 200, history_response.text

        items = history_response.json()["items"]

        matching_record = any(
            item["request_id"] == request_id
            and item["endpoint"] == "/generate"
            and item["status"] == "ok"
            for item in items
        )

        if matching_record:
            break

        if attempt < 9:
            time.sleep(0.5)

    assert matching_record, (
        f"Generated request {request_id} was not found in database history."
    )

    print("PASS: Successful request was recorded in PostgreSQL.")


def check_invalid_api_key(client: httpx.Client):
    response = client.post(
        f"{BASE_URL}/generate",
        headers={"X-API-Key": INVALID_API_KEY},
        json={"prompt": "This request should be rejected."},
    )

    assert response.status_code == 401

    print("PASS: Invalid API key was rejected with HTTP 401.")


def main():
    with httpx.Client(timeout=60.0) as client:
        check_health(client)
        check_valid_generate_request(client)
        check_invalid_api_key(client)

    print("\nAll integration checks passed!")


if __name__ == "__main__":
    main()
