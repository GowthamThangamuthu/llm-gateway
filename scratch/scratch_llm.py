from app.llm import LLMClient

llm = LLMClient()

response = llm.generate(
    prompt="Explain Python generators in 3 simple points.", temperature=0.7
)

print("\nGemini Response:")
print(response)
