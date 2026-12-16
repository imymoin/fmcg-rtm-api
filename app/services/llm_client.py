"""Minimal client for any OpenAI-compatible chat completions API (stdlib only)."""
import json
import urllib.request
from typing import Protocol

from app.errors import DomainError


class LLMClient(Protocol):
    def complete_json(self, system: str, user: str) -> dict: ...


class OpenAICompatibleClient:
    def __init__(self, api_key: str | None, base_url: str, model: str,
                 timeout: float = 20.0) -> None:
        self._api_key = api_key
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._model = model
        self._timeout = timeout

    def complete_json(self, system: str, user: str) -> dict:
        if not self._api_key:
            raise DomainError("LLM_NOT_CONFIGURED",
                              "Set LLM_API_KEY to enable note parsing.", status=503)
        payload = json.dumps({
            "model": self._model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}],
        }).encode()
        request = urllib.request.Request(self._url, data=payload, headers={
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            # Some providers reject urllib's default user agent
            "User-Agent": "fmcg-rtm-api/1.0",
        })
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                body = json.load(response)
            return json.loads(body["choices"][0]["message"]["content"])
        except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            raise DomainError("LLM_REQUEST_FAILED",
                              "The LLM provider did not return a usable response.",
                              status=502) from exc
