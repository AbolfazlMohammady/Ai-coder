import ipaddress
from functools import lru_cache
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI-Coder API"
    environment: str = "development"
    database_url: str = "postgresql+asyncpg://ai_coder:ai_coder@db:5432/ai_coder"
    cors_origins: str = "http://localhost:5173"

    inference_mode: Literal["mock", "local"] = "mock"
    inference_backend: str = "mock"
    llm_base_url: str = "http://llama-cpp:8080/v1"
    llm_api_key: str = "local-inference"
    llm_model: str = "local-model"
    llm_timeout_seconds: float = Field(default=120.0, gt=0, le=3600)
    llm_connect_timeout_seconds: float = Field(default=5.0, gt=0, le=120)
    llm_read_timeout_seconds: float = Field(default=120.0, gt=0, le=3600)
    llm_max_concurrency: int = Field(default=2, ge=1, le=64)
    llm_max_tokens: int = Field(default=1024, ge=1, le=131072)
    llm_temperature: float = Field(default=0.7, ge=0, le=2)
    agent_worker_enabled: bool = True
    agent_worker_poll_seconds: float = Field(default=0.5, gt=0, le=60)
    agent_worker_lease_seconds: int = Field(default=30, ge=10, le=600)

    celery_broker_url: str = "redis://redis:6379/0"
    background_dispatcher_enabled: bool = False
    outbox_poll_seconds: float = Field(default=1.0, gt=0, le=60)

    @field_validator("celery_broker_url")
    @classmethod
    def validate_celery_broker_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in {"redis", "rediss"} or not parsed.hostname:
            raise ValueError("CELERY_BROKER_URL must be a Redis URL.")
        hostname = parsed.hostname.rstrip(".").lower()
        service_names = {"redis", "localhost"}
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            address = None
        if hostname not in service_names and (
            address is None
            or not (address.is_private or address.is_loopback or address.is_link_local)
        ):
            raise ValueError("CELERY_BROKER_URL must target a private Redis service.")
        return value

    @field_validator("llm_base_url")
    @classmethod
    def validate_local_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("LLM_BASE_URL must be an absolute HTTP(S) URL.")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError(
                "LLM_BASE_URL must not contain credentials, query parameters or fragments."
            )
        hostname = parsed.hostname.rstrip(".").lower()
        service_names = {"llama-cpp", "vllm", "sglang", "ollama", "localhost"}
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            address = None
        if hostname not in service_names and (
            address is None or not (
                address.is_private or address.is_loopback or address.is_link_local
            )
        ):
            raise ValueError(
                "LLM_BASE_URL must target localhost, a private-network host, or a configured "
                "internal inference service. Public hosted endpoints are disabled."
            )
        return value.rstrip("/")

    @field_validator("llm_model")
    @classmethod
    def validate_model_id(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized or len(normalized) > 256:
            raise ValueError("LLM_MODEL must contain 1 to 256 characters.")
        if any(ord(char) < 32 or ord(char) == 127 for char in normalized):
            raise ValueError("LLM_MODEL must not contain control characters.")
        if normalized.startswith(("/", ".", "\\")) or "\\" in normalized:
            raise ValueError("LLM_MODEL must be a model ID, not a filesystem path.")
        if len(normalized) >= 2 and normalized[0].isalpha() and normalized[1] == ":":
            raise ValueError("LLM_MODEL must not be a Windows filesystem path.")
        if any(part in {".", ".."} for part in normalized.split("/")):
            raise ValueError("LLM_MODEL must not contain filesystem path segments.")
        if normalized.lower().endswith((".gguf", ".safetensors", ".bin", ".pt", ".pth")):
            raise ValueError("LLM_MODEL must be a runtime model ID, not an artifact filename.")
        return normalized

    @field_validator("llm_api_key")
    @classmethod
    def validate_local_api_key(cls, value: str) -> str:
        if not value or len(value) > 1024 or any(char in value for char in "\r\n"):
            raise ValueError("LLM_API_KEY must be a non-empty single-line value.")
        return value

    @model_validator(mode="after")
    def validate_inference_configuration(self) -> "Settings":
        backend = self.inference_backend.strip().lower()
        if self.inference_mode == "mock" and backend not in {"mock", "deterministic-mock"}:
            raise ValueError("INFERENCE_BACKEND must be 'mock' when INFERENCE_MODE=mock.")
        if self.inference_mode == "local" and backend in {"mock", "deterministic-mock"}:
            raise ValueError("Select a real local backend when INFERENCE_MODE=local.")
        return self

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
