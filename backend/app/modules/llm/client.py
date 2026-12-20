"""Async HTTP client for any OpenAI-compatible chat completions endpoint."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import Settings
from app.core.exceptions import ExternalProviderError, ServiceNotConfiguredError
from app.modules.llm.schemas import LLMCompletionResponse, LLMMessage


class OpenAICompatibleLLMClient:
    """Connects to OpenAI, Azure, vLLM, Ollama, or gateway proxies via env configuration."""

    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.llm_base_url.rstrip("/") if settings.llm_base_url else None
        self._api_key = (
            settings.llm_api_key.get_secret_value() if settings.llm_api_key is not None else None
        )
        self._model_name = settings.llm_model_name
        self._timeout = settings.llm_timeout_seconds
        self._default_temperature = settings.llm_temperature

    def _ensure_configured(self) -> tuple[str, str, str]:
        if not self._base_url or not self._api_key or not self._model_name:
            raise ServiceNotConfiguredError(
                "LLM provider is not configured. Set LLM_BASE_URL, LLM_API_KEY, and LLM_MODEL_NAME."
            )
        return self._base_url, self._api_key, self._model_name

    async def complete(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
        json_mode: bool = False,
    ) -> LLMCompletionResponse:
        base_url, api_key, model_name = self._ensure_configured()

        payload: dict[str, Any] = {
            "model": model_name,
            "messages": [msg.model_dump() for msg in messages],
            "temperature": self._default_temperature if temperature is None else temperature,
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPError as exc:
            raise ExternalProviderError(
                f"LLM provider request failed: {exc}",
                error_code="llm_request_failed",
            ) from exc

        choices = data.get("choices") or []
        if not choices or "message" not in choices[0]:
            raise ExternalProviderError("Malformed response returned by LLM provider.")

        usage_raw = data.get("usage") or {}
        usage = {
            key: int(value)
            for key, value in usage_raw.items()
            if isinstance(value, (int, float))
        }
        return LLMCompletionResponse(
            content=str(choices[0]["message"].get("content", "")),
            model=str(data.get("model", model_name)),
            usage=usage,
        )
