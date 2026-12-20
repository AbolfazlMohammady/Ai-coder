from collections.abc import AsyncIterator
from typing import Protocol


class ChatProvider(Protocol):
    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]: ...
