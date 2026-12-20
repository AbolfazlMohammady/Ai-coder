from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI-Coder API"
    environment: str = "development"
    database_url: str = "postgresql+asyncpg://ai_coder:ai_coder@db:5432/ai_coder"
    cors_origins: str = "http://localhost:5173"

    # Inference is local-first. The endpoint is an OpenAI-compatible *protocol*,
    # not a dependency on OpenAI's hosted service.
    llm_base_url: str = "http://llama-cpp:8080/v1"
    llm_api_key: str = "local-inference"
    llm_model: str = "local-model"
    llm_timeout_seconds: float = Field(default=300.0, gt=0, le=3600)
    llm_max_tokens: int = Field(default=2048, ge=1, le=131072)
    llm_temperature: float = Field(default=0.7, ge=0, le=2)
    inference_backend: str = "llama.cpp"

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
