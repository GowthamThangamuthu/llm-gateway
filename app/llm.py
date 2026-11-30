from google import genai
from google.genai import types
from google.genai.errors import APIError

from app.config import settings


class LLMClient:
    def __init__(self):
        self.client = genai.Client(api_key=settings.gemini_api_key)
        self.async_client = self.client.aio
        self.model = settings.gemini_model

    async def generate(self, prompt: str, temperature: float = 0.7) -> str:
        try:
            response = await self.async_client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=temperature),
            )

            return response.text

        except APIError as error:
            print(f"Gemini API error: {error}")
            raise
