from prometheus_client import Counter, Histogram

SUPPORTED_METRIC_BACKENDS = frozenset(
    {"mock", "vllm", "sglang", "llama.cpp", "ollama", "openai-compatible"}
)
BACKEND_ALIASES = {
    "llama_cpp": "llama.cpp",
    "deterministic-mock": "mock",
}


def normalize_backend(value: str) -> str:
    """Map config aliases to a finite metric/API label set."""
    normalized = BACKEND_ALIASES.get(value.strip().lower(), value.strip().lower())
    return normalized if normalized in SUPPORTED_METRIC_BACKENDS else "unknown"


INFERENCE_REQUESTS = Counter(
    "ai_coder_inference_requests_total",
    "Local inference requests by bounded outcome and error code.",
    ("mode", "backend", "outcome", "error_code"),
)
INFERENCE_DURATION = Histogram(
    "ai_coder_inference_duration_seconds",
    "End-to-end local inference request duration.",
    ("mode", "backend"),
    buckets=(0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30, 60, 120, 300),
)
INFERENCE_TIME_TO_FIRST_TOKEN = Histogram(
    "ai_coder_inference_time_to_first_token_seconds",
    "Time from local inference request start until the first streamed token.",
    ("mode", "backend"),
    buckets=(0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30, 60),
)
