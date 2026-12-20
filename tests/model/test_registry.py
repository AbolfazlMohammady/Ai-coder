from __future__ import annotations

import pytest

from app.providers.mock import DeterministicMockProvider
from app.providers.openai_compatible import OpenAICompatibleProvider
from app.providers import registry


def test_registry_selects_deterministic_mock(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(registry.settings, "inference_mode", "mock")
    monkeypatch.setattr(registry.settings, "inference_backend", "mock")
    assert isinstance(registry.get_chat_provider(), DeterministicMockProvider)


def test_registry_selects_self_hosted_provider_in_local_mode(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(registry.settings, "inference_mode", "local")
    monkeypatch.setattr(registry.settings, "inference_backend", "llama.cpp")
    assert isinstance(registry.get_chat_provider(), OpenAICompatibleProvider)


def test_registry_rejects_unknown_local_backend(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(registry.settings, "inference_mode", "local")
    monkeypatch.setattr(registry.settings, "inference_backend", "hosted-surprise")
    with pytest.raises(ValueError, match="Cloud fallback is disabled"):
        registry.get_chat_provider()
