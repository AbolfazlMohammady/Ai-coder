import asyncio
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.providers.openai_compatible import ProviderError, ProviderTimeoutError
from app.routers import conversations
from app.schemas import MessageCreate


class FakeScalars:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows


class FakeRequestSession:
    def __init__(self):
        self.added = []
        self.commits = 0

    async def get(self, model, key):
        return SimpleNamespace(id=key)

    def add(self, instance):
        self.added.append(instance)

    async def commit(self):
        self.commits += 1

    async def scalars(self, statement):
        user_message = next(
            (item for item in self.added if getattr(item, "role", None) == "user"),
            None,
        )
        rows = []
        if user_message is not None:
            rows.append(user_message)
        return FakeScalars(rows)


class FakeWriteSession:
    def __init__(self):
        self.added = []
        self.commits = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    def add(self, instance):
        self.added.append(instance)

    async def commit(self):
        self.commits += 1


class FakeProvider:
    def __init__(self, tokens=(), error=None):
        self.tokens = list(tokens)
        self.error = error
        self.closed = False
        self.received_messages = None

    async def stream(self, messages):
        self.received_messages = messages
        try:
            for token in self.tokens:
                yield token
            if self.error is not None:
                raise self.error
        finally:
            self.closed = True


async def collect(response):
    return "".join([chunk async for chunk in response.body_iterator])


@pytest.fixture
def chat_harness(monkeypatch):
    request_session = FakeRequestSession()
    write_session = FakeWriteSession()
    provider = FakeProvider(tokens=["hello", " world"])
    factory_calls = []

    monkeypatch.setattr(conversations, "SessionLocal", lambda: write_session)
    monkeypatch.setattr(
        conversations,
        "get_chat_provider",
        lambda: factory_calls.append(True) or provider,
    )
    return request_session, write_session, provider, factory_calls


@pytest.mark.asyncio
async def test_chat_streams_provider_deltas_and_persists_only_complete_answer(chat_harness):
    request_session, write_session, provider, factory_calls = chat_harness
    conversation_id = uuid4()

    response = await conversations.chat(
        conversation_id,
        MessageCreate(content="hello"),
        request_session,
    )
    body = await collect(response)

    assert '"type": "delta"' in body
    assert '"content": "hello"' in body
    assert '"content": " world"' in body
    assert '"type": "done"' in body
    assert '"type": "error"' not in body
    assert len(factory_calls) == 1
    assert provider.received_messages == [{"role": "user", "content": "hello"}]
    assert [message.role for message in write_session.added] == ["assistant"]
    assert write_session.added[0].content == "hello world"
    assert write_session.commits == 1
    assert provider.closed


@pytest.mark.asyncio
async def test_chat_normalizes_provider_errors_and_does_not_persist_partial_answer(monkeypatch):
    request_session = FakeRequestSession()
    write_session = FakeWriteSession()
    # Deliberately include sensitive-looking transport details. The route must not echo them.
    provider = FakeProvider(
        tokens=["partial"],
        error=ProviderError(
            "Bearer secret at http://private-inference:8080/v1",
            code="configured_model_not_loaded",
        ),
    )
    monkeypatch.setattr(conversations, "SessionLocal", lambda: write_session)
    monkeypatch.setattr(conversations, "get_chat_provider", lambda: provider)

    response = await conversations.chat(
        uuid4(),
        MessageCreate(content="question"),
        request_session,
    )
    body = await collect(response)

    assert '"type": "delta"' in body
    assert '"type": "error"' in body
    assert '"code": "model_not_loaded"' in body
    assert "configured model is not loaded" in body
    assert "Bearer secret" not in body
    assert "private-inference" not in body
    assert write_session.added == []
    assert write_session.commits == 0
    assert provider.closed


@pytest.mark.asyncio
async def test_chat_timeout_uses_stable_actionable_error_and_no_assistant_write(monkeypatch):
    request_session = FakeRequestSession()
    write_session = FakeWriteSession()
    provider = FakeProvider(tokens=[], error=ProviderTimeoutError("internal detail"))
    monkeypatch.setattr(conversations, "SessionLocal", lambda: write_session)
    monkeypatch.setattr(conversations, "get_chat_provider", lambda: provider)

    response = await conversations.chat(
        uuid4(),
        MessageCreate(content="question"),
        request_session,
    )
    body = await collect(response)

    assert '"code": "inference_timeout"' in body
    assert "timed out" in body
    assert "internal detail" not in body
    assert write_session.added == []
    assert provider.closed


@pytest.mark.asyncio
async def test_client_disconnect_closes_provider_without_persisting_partial_answer(monkeypatch):
    request_session = FakeRequestSession()
    write_session = FakeWriteSession()
    provider = FakeProvider(tokens=["partial"])

    async def blocking_stream(messages):
        try:
            yield "partial"
            await asyncio.Event().wait()
        finally:
            provider.closed = True

    provider.stream = blocking_stream
    monkeypatch.setattr(conversations, "SessionLocal", lambda: write_session)
    monkeypatch.setattr(conversations, "get_chat_provider", lambda: provider)

    response = await conversations.chat(
        uuid4(),
        MessageCreate(content="question"),
        request_session,
    )
    iterator = response.body_iterator
    first = await anext(iterator)
    assert '"type": "delta"' in first

    await iterator.aclose()

    assert provider.closed
    assert write_session.added == []
    assert write_session.commits == 0


@pytest.mark.asyncio
async def test_empty_provider_stream_is_not_saved_as_completed_answer(monkeypatch):
    request_session = FakeRequestSession()
    write_session = FakeWriteSession()
    provider = FakeProvider(tokens=[])
    monkeypatch.setattr(conversations, "SessionLocal", lambda: write_session)
    monkeypatch.setattr(conversations, "get_chat_provider", lambda: provider)

    response = await conversations.chat(
        uuid4(),
        MessageCreate(content="question"),
        request_session,
    )
    body = await collect(response)

    assert '"code": "inference_empty_response"' in body
    assert "Tool-call execution is not enabled" in body
    assert write_session.added == []
    assert write_session.commits == 0
    assert provider.closed


@pytest.mark.asyncio
async def test_chat_reports_persistence_failure_without_emitting_done(monkeypatch):
    request_session = FakeRequestSession()
    write_session = FakeWriteSession()
    provider = FakeProvider(tokens=["generated answer"])

    async def failed_commit():
        raise RuntimeError("database connection details must not be exposed")

    write_session.commit = failed_commit
    monkeypatch.setattr(conversations, "SessionLocal", lambda: write_session)
    monkeypatch.setattr(conversations, "get_chat_provider", lambda: provider)

    response = await conversations.chat(
        uuid4(),
        MessageCreate(content="question"),
        request_session,
    )
    body = await collect(response)

    assert '"code": "conversation_persistence_error"' in body
    assert "database connection details" not in body
    assert '"type": "done"' not in body
    assert write_session.added[0].role == "assistant"
    assert provider.closed
