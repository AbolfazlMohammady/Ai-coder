from functools import lru_cache

from app.config import settings
from app.providers.openai_compatible import OpenAICompatibleProvider


@lru_cache
def get_chat_provider() -> OpenAICompatibleProvider:
    supported = {"vllm", "sglang", "llama.cpp", "llama_cpp", "ollama", "openai-compatible"}
    backend = settings.inference_backend.strip().lower()
    if backend not in supported:
        raise ValueError(f"Unsupported inference backend: {settings.inference_backend}")
    # These runtimes share a compatible wire protocol; engine-specific behavior is
    # configured at process launch and is not assumed to be capability-equivalent.
    return OpenAICompatibleProvider()
