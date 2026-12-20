# coding:utf-8
"""A small client for the local Ollama server: which models are installed, chat, and freeing memory.

Only the standard library is used, so the app gains no dependency for an optional feature.
"""

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import List, Optional

DEFAULT_URL = "http://localhost:11434"
# A batch of 20 lines and its translation fit easily; Ollama's own default (4096 or less) can cut long batches.
CONTEXT_TOKENS = 8192
REPLY_TIMEOUT_SECONDS = 600


class OllamaUnavailable(Exception):
    """Ollama is not installed, not running, or not answering."""


@dataclass(frozen=True)
class OllamaClient:
    url: str = DEFAULT_URL

    def installed_models(self) -> List[str]:
        reply = self._request("GET", "/api/tags", timeout=5)
        return sorted(model["name"] for model in reply.get("models", []))

    def chat(self, model: str, prompt: str) -> str:
        body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False,
                # Thinking models (Gemma 4, Qwen 3.5) think by default: slower, and a translation needs none.
                "think": False,
                # Temperature 0, so a translation is repeatable and the model does not drift from the source.
                "options": {"temperature": 0, "num_ctx": CONTEXT_TOKENS}}
        try:
            reply = self._request("POST", "/api/chat", body, timeout=REPLY_TIMEOUT_SECONDS)
        except _ThinkNotSupported:
            del body["think"]
            reply = self._request("POST", "/api/chat", body, timeout=REPLY_TIMEOUT_SECONDS)
        return reply["message"]["content"]

    def release(self, model: str) -> None:
        """Unload the model now instead of after Ollama's idle timeout, so transcription gets the memory back."""
        self._request("POST", "/api/generate", {"model": model, "keep_alive": 0}, timeout=30)

    def _request(self, method: str, path: str, body: Optional[dict] = None, timeout: float = 30) -> dict:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(self.url + path, data=data, method=method,
                                         headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            message = error.read().decode("utf-8", "replace")
            if error.code == 400 and "think" in message:
                raise _ThinkNotSupported() from error
            raise OllamaUnavailable(f"Ollama: {message.strip() or error.reason}") from error
        except (urllib.error.URLError, OSError) as error:
            raise OllamaUnavailable(str(error)) from error


class _ThinkNotSupported(Exception):
    """The model has no thinking switch, so the request must go without one."""
