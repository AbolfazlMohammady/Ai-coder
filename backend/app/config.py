from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI-Coder API"
    environment: str = "development"
    database_url: str = "postgresql+asyncpg://ai_coder:ai_coder@db:5432/ai_coder"
    cors_origins: str = "http://localhost:5173"

    # OpenAI-compatible wire protocol to a self-hosted runtime, never an implicit cloud client.
    llm_base_url: str = "http://llama-cpp:8080/v1"
    llm_api_key: str = "local-inference"
    llm_model: str = "local-model"
    inference_backend: str = "llama.cpp"

    llm_timeout_seconds: float = Field(default=120.0, gt=0, le=3600)
    llm_connect_timeout_seconds: float = Field(default=5.0, gt=0, le=120)
    llm_read_timeout_seconds: float = Field(default=120.0, gt=0, le=3600)
    llm_max_concurrency: int = Field(default=2, ge=1, le=64)
    llm_max_tokens: int = Field(default=1024, ge=1, le=131072)
    llm_temperature: float = Field(default=0.7, ge=0, le=2)

    @model_validator(mode="after")
    def validate_inference_configuration(self) -> "Settings":
        backend = self.inference_backend.strip().lower()
        hosted = {"openai", "anthropic", "gemini", "openrouter"}
        if backend in hosted:
            raise ValueError(
                "Hosted inference backends are not supported. Configure a self-hosted "
                "OpenAI-compatible runtime; no remote fallback is available."
            )
        return self

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
