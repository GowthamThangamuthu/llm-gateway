# Day 8 – LLM Gateway: Async Programming, Concurrency & Automated Testing

## 1. Async Gemini Integration

Converted the existing synchronous Gemini integration into an asynchronous implementation.

**Concepts learned:**
- `async def`: Defines an asynchronous function.
- `await`: Waits for an asynchronous operation without blocking the event loop.
- `client.aio`: Provides the asynchronous interface of the Google GenAI SDK.
- Async programming is useful for I/O-bound operations such as external API calls.

**Implementation:**
- Updated `LLMClient.generate()` to use `async def`.
- Used `self.client.aio` for asynchronous Gemini communication.
- Added `await` to the Gemini API call.
- Converted the FastAPI `/generate` endpoint into an asynchronous endpoint.

**Key takeaway:** Async does not make Gemini generate responses faster. It allows our application to handle other work while waiting for Gemini.

## 2. Concurrent Requests Using asyncio

Learned how to execute multiple asynchronous operations concurrently.

**Concepts learned:**

- `asyncio.gather()`: Runs multiple awaitable tasks concurrently and collects their results.
- `asyncio.run()`: Executes an asynchronous entry-point function.
- `time.perf_counter()`: Measures execution time.
- `httpx.AsyncClient`: Sends asynchronous HTTP requests.

**Practical implementation:**

Created `scratch/benchmark_concurrency.py` to send three concurrent requests to our LLM Gateway.

**Result:**
- All 3 requests returned HTTP 200.
- Total execution time: 4.55 seconds.

Also tested 10 concurrent requests.

## 3. Controlled Concurrency Using asyncio.Semaphore

**Problem:**

Sending too many requests simultaneously can cause:
- API rate limiting.
- Too many simultaneous connections.
- Increased resource usage.

**Solution:** `asyncio.Semaphore`

```python
semaphore = asyncio.Semaphore(3)

async with semaphore:
    response = await client.post(URL, json=payload)
```

**How it works:**
- Allows a maximum of 3 tasks inside the protected section.
- Additional tasks wait for an available slot.
- When a task finishes, its semaphore slot is automatically released.

**Practical result:**
- Sent 10 requests.
- All 10 returned HTTP 200.
- Execution time: 5.30 seconds.

## 4. Shared-State Protection Using asyncio.Lock

Learned how to protect shared variables when multiple asynchronous tasks access them.

```python
lock = asyncio.Lock()

async with lock:
    active_requests += 1
```

**Key difference:**

| Semaphore | Lock |
|---|---|
| Controls how many tasks can enter | Allows only one task at a time |
| Configurable capacity | Exclusive access |
| Used to limit concurrent requests | Used to protect shared data |

**Practical implementation:**
- Created `active_requests` counter.
- Created `max_concurrent_requests` counter.
- Used `asyncio.Lock()` to protect counter updates.
- Used `finally` to ensure the active counter is decremented.

**Final result:**
- Total requests: 10
- Maximum concurrent requests: 3
- Successful responses: 10
- Maximum concurrency verified: 3

## 5. Automated Testing Using pytest

**Problem with testing real LLM integrations:**
- Consumes API quota.
- Depends on external service availability.
- Slower test execution.
- Responses may vary.

**Solution:** Fake LLM Client.

Created a fake implementation:

```python
class FakeLLMClient:
    model = "fake-model"

    async def generate(self, prompt, temperature=0.7):
        return "This is a fake LLM response."
```

The fake client behaves like our real LLM client but does not call Gemini.

### Testing tools learned

| Tool | Purpose |
|---|---|
| pytest | Runs automated tests |
| TestClient | Tests FastAPI endpoints without manually starting Uvicorn |
| FakeLLMClient | Replaces actual Gemini integration |
| monkeypatch | Temporarily replaces objects during testing |
| assert | Verifies expected results |

### Dependency Isolation Using monkeypatch

```python
monkeypatch.setattr(generate_router, "llm_client", FakeLLMClient())
```

This temporarily replaces the real LLM client with the fake client during testing.

After the test finishes, pytest restores the original object.

**Key takeaway:** We can test our API independently of the external Gemini provider.

## 6. Automated Tests Implemented

Created `tests/test_generate.py` and implemented five tests.

| Test | Expected behaviour | Result |
|---|---|---|
| `test_generate_success` | Successful LLM response – HTTP 200 | PASSED |
| `test_generate_invalid_request` | Invalid input – HTTP 422 | PASSED |
| `test_generate_llm_failure` | LLM failure – HTTP 503 | PASSED |
| `test_generate_default_temperature` | Default temperature is 0.7 | PASSED |
| `test_generate_forwards_prompt` | User prompt reaches LLM client correctly | PASSED |

**Final test execution:**

```powershell
python -m pytest -v
```

Result:

```text
collected 5 items

5 passed in 2.73s
```

All five automated tests passed successfully.

## 7. FastAPI Revision

Revised the following concepts using our LLM Gateway implementation:

1. FastAPI class and application instance.
2. Routing and decorators.
3. GET vs POST.
4. Pydantic request validation.
5. Request models vs response models.
6. Async endpoints and await.
7. HTTPException and HTTP status codes.
8. TestClient.
9. Fake clients and dependency isolation.

## 8. Important Technical Takeaways

- Async programming improves application efficiency for I/O-bound operations.
- `asyncio.gather()` executes multiple asynchronous tasks concurrently.
- `asyncio.Semaphore()` controls concurrency.
- `asyncio.Lock()` protects shared state.
- `try-except` handles errors gracefully.
- `raise` propagates exceptions to the calling layer.
- `HTTPException` converts application errors into HTTP responses.
- Pydantic validates incoming request data and outgoing response models.
- Fake clients allow us to test application logic without external API calls.
- Automated testing helps catch regressions and verify expected behaviour.

## Day 8 Completion Summary

**Major implementation tasks completed:**

- [x] Async Gemini integration
- [x] Async FastAPI endpoint
- [x] Concurrent HTTP requests
- [x] Controlled concurrency using Semaphore
- [x] Shared-state protection using Lock
- [x] Concurrency measurement
- [x] Fake LLM Client
- [x] Five automated pytest tests
- [x] Full test suite execution
- [x] FastAPI fundamentals revision

**Final outcome:** Successfully implemented asynchronous LLM communication, controlled concurrent requests and automated testing for the LLM Gateway.

All 5 automated tests passed.
