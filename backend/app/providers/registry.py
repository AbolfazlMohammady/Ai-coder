from app.config import settings
from app.providers.mock import DeterministicMockProvider
from app.providers.openai_compatible import OpenAICompatibleProvider


def get_chat_provider():
    """Build the provider for the current immutable process settings.

    Do not cache this factory: tests and embedding applications may construct Settings
    variants, and stale cached providers can accidentally cross the mock/local boundary.
    """
    if settings.inference_mode == "mock":
        return DeterministicMockProvider()

    supported = {"vllm", "sglang", "llama.cpp", "llama_cpp", "ollama", "openai-compatible"}
    backend = settings.inference_backend.strip().lower()
    if backend not in supported:
        raise ValueError(
            f"Unsupported local inference backend: {settings.inference_backend}. "
            "Cloud fallback is disabled."
        )
    return OpenAICompatibleProvider()
