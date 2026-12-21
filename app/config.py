from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str
    environment: str
    debug: bool

    gemini_api_key: str
    gemini_model: str

    gateway_api_keys: str = ""
    log_prompts: bool = False

    # PostgreSQL configuration
    database_url: str = "postgresql+asyncpg://gateway:gateway@localhost:5432/gateway"

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    @property
    def allowed_keys(self) -> set[str]:
        return {key.strip() for key in self.gateway_api_keys.split(",") if key.strip()}

    gemini_input_price_per_million: str = "0.30"
    gemini_output_price_per_million: str = "2.50"
    gemini_free_tier: bool = True


settings = Settings()
