from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.providers.mock import DeterministicMockProvider
from app.providers.registry import get_chat_provider


def test_default_config_is_explicit_demo_mock():
    config = Settings(_env_file=None)
    assert config.inference_mode == "mock"
    assert config.inference_backend == "mock"
    assert config.llm_max_concurrency == 2


def test_local_mode_rejects_mock_backend():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, inference_mode="local", inference_backend="mock")


def test_mock_mode_rejects_local_backend():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, inference_mode="mock", inference_backend="llama.cpp")


@pytest.mark.asyncio
async def test_mock_output_is_deterministic_and_labelled():
    provider = DeterministicMockProvider()
    messages = [{"role": "user", "content": "sample"}]
    one = "".join([chunk async for chunk in provider.stream(messages)])
    two = "".join([chunk async for chunk in provider.stream(messages)])
    assert one == two
    assert "DEMO MOCK" in one
    assert "NOT AN AI MODEL" in one


@pytest.mark.parametrize(
    "url",
    [
        "https://api.openai.com/v1",
        "https://api.anthropic.com/v1",
        "https://generativelanguage.googleapis.com/v1",
        "https://openrouter.ai/api/v1",
        "https://example.com/v1",
    ],
)
def test_public_hosted_urls_are_rejected(url):
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            inference_mode="local",
            inference_backend="openai-compatible",
            llm_base_url=url,
        )


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:8080/v1",
        "http://127.0.0.1:8080/v1",
        "http://llama-cpp:8080/v1",
        "http://192.168.1.20:8080/v1",
    ],
)
def test_local_and_private_endpoints_are_allowed(url):
    config = Settings(
        _env_file=None,
        inference_mode="local",
        inference_backend="llama.cpp",
        llm_base_url=url,
    )
    assert config.llm_base_url == url


@pytest.mark.parametrize(
    "url",
    [
        "http://user:password@localhost:8080/v1",
        "http://localhost:8080/v1?token=secret",
        "http://localhost:8080/v1#fragment",
    ],
)
def test_local_endpoint_rejects_embedded_credentials_and_url_metadata(url):
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            inference_mode="local",
            inference_backend="llama.cpp",
            llm_base_url=url,
        )


@pytest.mark.parametrize(
    "model_id",
    [
        "/models/private/model.gguf",
        "./models/model.gguf",
        "C:\\models\\model.gguf",
        "models/model.gguf",
    ],
)
def test_model_id_rejects_filesystem_paths_and_artifact_filenames(model_id):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, llm_model=model_id)


def test_hugging_face_style_model_id_is_allowed():
    config = Settings(_env_file=None, llm_model="Qwen/Qwen3-0.6B")
    assert config.llm_model == "Qwen/Qwen3-0.6B"


@pytest.mark.parametrize("model_id", ["", "  ", "model\nwith-control", "x" * 257])
def test_model_id_must_be_bounded_and_single_line(model_id):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, llm_model=model_id)


def test_model_id_is_trimmed():
    config = Settings(_env_file=None, llm_model="  model-a  ")
    assert config.llm_model == "model-a"


def test_provider_factory_selects_explicit_local_runtime(monkeypatch):
    from app.providers import registry
    from app.providers.openai_compatible import OpenAICompatibleProvider

    monkeypatch.setattr(registry.settings, "inference_mode", "local")
    monkeypatch.setattr(registry.settings, "inference_backend", "llama.cpp")

    assert isinstance(get_chat_provider(), OpenAICompatibleProvider)


def test_provider_factory_selects_explicit_mock(monkeypatch):
    from app.providers import registry

    monkeypatch.setattr(registry.settings, "inference_mode", "mock")
    monkeypatch.setattr(registry.settings, "inference_backend", "mock")
    assert isinstance(get_chat_provider(), DeterministicMockProvider)
