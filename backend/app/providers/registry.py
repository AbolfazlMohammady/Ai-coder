from functools import lru_cache

from app.config import settings
from app.providers.openai_compatible import OpenAICompatibleProvider


@lru_cache
def get_chat_provider() -> OpenAICompatibleProvider:
    supported = {"vllm", "sglang", "llama.cpp", "llama_cpp", "ollama", "openai-compatible"}
    backend = settings.inference_backend.strip().lower()
    if backend not in supported:
        raise ValueError(
            f"Unsupported inference backend: {settings.inference_backend}. "
            "Select a configured self-hosted runtime; cloud fallback is disabled."
        )
    # Engine-specific launch options determine actual capabilities. This adapter only
    # promises the shared OpenAI-compatible text streaming protocol.
    return OpenAICompatibleProvider()
