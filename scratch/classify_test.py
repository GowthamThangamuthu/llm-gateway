import asyncio

from app.llm import LLMClient


async def main():
    client = LLMClient()

    result = await client.classify("Database connection failed in production")

    print("\nClassification Result:")
    print(result)

    print("\nLabel:", result.label)
    print("Confidence:", result.confidence)
    print("Reason:", result.reason)


if __name__ == "__main__":
    asyncio.run(main())
