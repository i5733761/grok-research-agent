"""Model clients.

``GrokClient`` speaks the OpenAI chat-completions shape against xAI's
OpenAI-compatible endpoint. The SDK is imported inside the call so that the
offline mode and the test suite run without it installed.

Anything with a ``complete(system, user) -> str`` method can stand in for a
client; the tests use a stub.
"""

from __future__ import annotations

import os
from typing import Protocol, runtime_checkable

DEFAULT_BASE_URL = "https://api.x.ai/v1"
DEFAULT_MODEL = "grok-4"
DEFAULT_TEMPERATURE = 0.2
DEFAULT_TIMEOUT = 90.0


@runtime_checkable
class ChatClient(Protocol):
    """The single capability the summarizer needs."""

    def complete(self, system: str, user: str) -> str:  # pragma: no cover - protocol
        ...


class GrokClient:
    """Chat client for the xAI Grok API."""

    def __init__(
        self,
        api_key: str,
        model: str = DEFAULT_MODEL,
        base_url: str = DEFAULT_BASE_URL,
        temperature: float = DEFAULT_TEMPERATURE,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        if not api_key:
            raise ValueError("an API key is required for GrokClient")
        self.model = model
        self.base_url = base_url
        self.temperature = temperature
        self.timeout = timeout
        self._api_key = api_key
        self._client = None

    def _sdk(self):
        if self._client is None:
            try:
                from openai import OpenAI
            except ImportError as exc:  # pragma: no cover - depends on environment
                raise RuntimeError(
                    "the openai package is needed for API mode: pip install -r requirements.txt"
                ) from exc
            self._client = OpenAI(
                api_key=self._api_key, base_url=self.base_url, timeout=self.timeout
            )
        return self._client

    def complete(self, system: str, user: str) -> str:
        response = self._sdk().chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        content = response.choices[0].message.content or ""
        if not content.strip():
            raise RuntimeError("the model returned an empty reply")
        return content


def from_env(model: str | None = None, api_key: str | None = None) -> GrokClient | None:
    """Build a client from the environment, or ``None`` when there is no key."""
    key = api_key or os.environ.get("XAI_API_KEY", "").strip()
    if not key:
        return None
    chosen = (model or os.environ.get("XAI_MODEL", DEFAULT_MODEL)).strip() or DEFAULT_MODEL
    base_url = os.environ.get("XAI_BASE_URL", DEFAULT_BASE_URL).strip() or DEFAULT_BASE_URL
    return GrokClient(api_key=key, model=chosen, base_url=base_url)
