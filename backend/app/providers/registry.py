from functools import lru_cache

from app.config import settings
from app.providers.openai_compatible import OpenAICompatibleProvider


@lru_cache
def get_chat_provider() -> OpenAICompatibleProvider:
    backend = settings.inference_backend.strip().lower()
    supported = {"vllm", "sglang", "llama.cpp", "llama_cpp", "ollama", "openai-compatible"}
    if backend not in supported:
        raise ValueError(f"Unsupported inference backend: {settings.inference_backend}")
    # vLLM, SGLang, llama.cpp and Ollama expose compatible protocol surfaces.
    # Their engine-specific launch/configuration remains in Compose and model profiles.
    return OpenAICompatibleProvider()
