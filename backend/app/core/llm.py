"""
LLM provider abstraction.

Both adapters implement the same interface so the rest of the app never
branches on provider. Switching providers is purely `LLM_PROVIDER=...` in
the environment — see config.py and .env.example.
"""
from __future__ import annotations

import abc
import logging

import httpx

from app.core.config import Settings, get_settings

logger = logging.getLogger("lenny.llm")


class ProviderUnavailableError(Exception):
    """Raised when the configured provider cannot serve a request (down key, unreachable daemon)."""


class LLMClient(abc.ABC):
    provider_name: str
    model_name: str

    @abc.abstractmethod
    async def complete(self, system: str, messages: list[dict], max_tokens: int = 1200) -> str:
        """Return a single completion string for the given system prompt + message history."""

    @abc.abstractmethod
    async def health(self) -> bool:
        """Return True if the provider is currently reachable/usable."""


class AnthropicClient(LLMClient):
    def __init__(self, settings: Settings):
        self.provider_name = "anthropic"
        self.model_name = settings.anthropic_model
        self._api_key = settings.anthropic_api_key

    async def complete(self, system: str, messages: list[dict], max_tokens: int = 1200) -> str:
        if not self._api_key:
            raise ProviderUnavailableError(
                "ANTHROPIC_API_KEY is not set. Set it in .env or switch LLM_PROVIDER=ollama."
            )
        import anthropic

        client = anthropic.AsyncAnthropic(api_key=self._api_key)
        try:
            resp = await client.messages.create(
                model=self.model_name,
                max_tokens=max_tokens,
                system=system,
                messages=messages,
            )
        except anthropic.APIError as exc:
            logger.error("anthropic_api_error", extra={"error": str(exc)})
            raise ProviderUnavailableError(f"Anthropic API error: {exc}") from exc
        return "".join(block.text for block in resp.content if block.type == "text")

    async def health(self) -> bool:
        return bool(self._api_key)


class OllamaClient(LLMClient):
    def __init__(self, settings: Settings):
        self.provider_name = "ollama"
        self.model_name = settings.ollama_model
        self._base_url = settings.ollama_base_url.rstrip("/")

    async def complete(self, system: str, messages: list[dict], max_tokens: int = 1200) -> str:
        prompt_messages = [{"role": "system", "content": system}, *messages]
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(
                    f"{self._base_url}/api/chat",
                    json={
                        "model": self.model_name,
                        "messages": prompt_messages,
                        "stream": False,
                        "options": {"num_predict": max_tokens},
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                return data.get("message", {}).get("content", "")
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            logger.error("ollama_unreachable", extra={"error": str(exc)})
            raise ProviderUnavailableError(
                f"Ollama is unreachable at {self._base_url}. Is `ollama serve` running "
                f"and has `ollama pull {self.model_name}` been run?"
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise ProviderUnavailableError(f"Ollama returned an error: {exc}") from exc

    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(f"{self._base_url}/api/tags")
                return resp.status_code == 200
        except (httpx.ConnectError, httpx.TimeoutException):
            return False


def get_llm_client(settings: Settings | None = None) -> LLMClient:
    settings = settings or get_settings()
    if settings.llm_provider == "anthropic":
        return AnthropicClient(settings)
    return OllamaClient(settings)
