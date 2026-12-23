from pydantic import ValidationError

from app.schemas import LLMRequest, LLMResponse

request = LLMRequest(prompt="Explain Python generators", temperature=0.7)

print(request)
print(request.model_dump())

# Test invalid input
try:
    invalid_request = LLMRequest(prompt="", temperature=3.0)
except ValidationError as error:
    print("\nValidation errors:")
    print(error)


# Test response model
response = LLMResponse(
    response="Generators produce values one at a time.",
    model="gemini-2.5-flash",
    success=True,
)

print("\nLLM Response:")
print(response)
print(response.model_dump())
