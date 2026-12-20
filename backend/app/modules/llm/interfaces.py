"""Provider-agnostic LLM client interface."""

from __future__ import annotations

from typing import Protocol

from app.modules.llm.schemas import LLMCompletionResponse, LLMMessage


class LLMClient(Protocol):
    async def complete(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
        json_mode: bool = False,
    ) -> LLMCompletionResponse: ...
