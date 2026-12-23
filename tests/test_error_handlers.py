from fastapi.testclient import TestClient

from app.exceptions import LLMBadResponseError, LLMUnavailableError
from app.main import app


async def raise_unavailable():
    raise LLMUnavailableError("Internal provider error - do not expose")


async def raise_bad_response():
    raise LLMBadResponseError("Internal malformed response details")


# Temporary endpoints used only by this test script
app.add_api_route("/test/unavailable", raise_unavailable, methods=["GET"])

app.add_api_route("/test/bad-response", raise_bad_response, methods=["GET"])


client = TestClient(app)

# Test 503
response = client.get("/test/unavailable")

print("UNAVAILABLE STATUS:", response.status_code)
print("UNAVAILABLE BODY:", response.json())
print("REQUEST ID:", response.headers.get("x-request-id"))

print("-" * 50)

# Test 502
response = client.get("/test/bad-response")

print("BAD RESPONSE STATUS:", response.status_code)
print("BAD RESPONSE BODY:", response.json())
print("REQUEST ID:", response.headers.get("x-request-id"))
