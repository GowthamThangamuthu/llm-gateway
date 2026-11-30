import asyncio
import time

import httpx


URL = "http://127.0.0.1:8000/generate"

# Track active requests
active_requests = 0
max_concurrent_requests = 0

# Protect shared counters
lock = asyncio.Lock()


async def send_request(client, prompt, semaphore):
    global active_requests, max_concurrent_requests

    async with semaphore:
        # Update concurrency counters safely
        async with lock:
            active_requests += 1

            max_concurrent_requests = max(max_concurrent_requests, active_requests)

            print(f"Active requests: {active_requests}")

        try:
            # Send request to FastAPI
            response = await client.post(
                URL,
                json={
                    "prompt": prompt,
                    "temperature": 0.7,
                },
            )

            return response

        finally:
            # Decrease counter when request finishes
            async with lock:
                active_requests -= 1


async def main():
    prompts = [f"Explain Python concept number {i} in 2 points." for i in range(1, 11)]

    # Allow maximum 3 concurrent requests
    semaphore = asyncio.Semaphore(3)

    start_time = time.perf_counter()

    async with httpx.AsyncClient(timeout=60.0) as client:
        tasks = [send_request(client, prompt, semaphore) for prompt in prompts]

        responses = await asyncio.gather(*tasks)

    end_time = time.perf_counter()

    # Display individual request status
    for index, response in enumerate(responses, start=1):
        print(f"Request {index}: HTTP {response.status_code}")

    print("\n========== BENCHMARK RESULTS ==========")
    print(f"Total requests: {len(prompts)}")
    print(f"Maximum concurrent requests: {max_concurrent_requests}")
    print(f"Total execution time: {end_time - start_time:.2f} seconds")


if __name__ == "__main__":
    asyncio.run(main())
