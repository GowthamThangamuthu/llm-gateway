from app.config import settings

print("Application:", settings.app_name)
print("Environment:", settings.environment)
print("Debug:", settings.debug)
print("Gemini Model:", settings.gemini_model)
print("API Key Loaded:", bool(settings.gemini_api_key))
