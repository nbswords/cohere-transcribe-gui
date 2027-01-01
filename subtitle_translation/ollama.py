# coding:utf-8
"""A small client for the local Ollama server: which models are installed, chat, and freeing memory.

Only the standard library is used, so the app gains no dependency for an optional feature.
"""

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import List, Optional

from .chat import RunawayReply

DEFAULT_URL = "http://localhost:11434"
# A batch of 20 lines and its translation fit easily; Ollama's own default (4096 or less) can cut long batches.
CONTEXT_TOKENS = 8192
REPLY_TIMEOUT_SECONDS = 600
# Ollama stops a reply that repeats one token, but not one that repeats a phrase ("あ、あ、あ、…"): that ran on
# for thousands of tokens. A translation is about as long as its source, so a reply past this is stuck.
MIN_REPLY_TOKENS_ALLOWED = 2048
REPLY_TOKENS_ALLOWED_PER_PROMPT_CHARACTER = 2
# Holds back repeats when a reply is asked for again after getting stuck. Every line found that got stuck came
# through at 1.1, and laughter kept its repeats; other replies go without it, so they stay as they were measured.
REPEAT_PENALTY_AFTER_A_LOOP = 1.1
# Ollama's words for a reply it stopped because one token kept repeating.
REPEATED_TOKEN_ERROR = "token repeat limit"
# A character outside the model's vocabulary comes as its UTF-8 bytes, and Ollama passes them on spelled out:
# "<0xE8><0xAB><0x82>" for 諂.
SPELLED_OUT_BYTES = re.compile(r"(?:<0x[0-9A-F]{2}>)+")


class OllamaUnavailable(Exception):
    """Ollama is not installed, not running, or not answering."""


@dataclass(frozen=True)
class OllamaClient:
    url: str = DEFAULT_URL

    def installed_models(self) -> List[str]:
        reply = self._request("GET", "/api/tags", timeout=5)
        return sorted(model["name"] for model in reply.get("models", []))

    def chat(self, model: str, prompt: str) -> str:
        """The model's reply; raises RunawayReply when it got stuck repeating itself twice."""
        try:
            return self._ask(model, prompt)
        except RunawayReply:
            return self._ask(model, prompt, repeat_penalty=REPEAT_PENALTY_AFTER_A_LOOP)

    def _ask(self, model: str, prompt: str, **extra_options: float) -> str:
        body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False,
                # Thinking models (Gemma 4, Qwen 3.5) think by default: slower, and a translation needs none.
                "think": False,
                # Temperature 0, so a translation is repeatable and the model does not drift from the source.
                "options": {"temperature": 0, "num_ctx": CONTEXT_TOKENS, "num_predict": _reply_tokens_allowed(prompt),
                            **extra_options}}
        try:
            reply = self._request("POST", "/api/chat", body, timeout=REPLY_TIMEOUT_SECONDS)
        except _ThinkNotSupported:
            del body["think"]
            reply = self._request("POST", "/api/chat", body, timeout=REPLY_TIMEOUT_SECONDS)
        if reply.get("done_reason") == "length":
            raise RunawayReply("the reply reached its length limit")
        return SPELLED_OUT_BYTES.sub(_characters_of_bytes, reply["message"]["content"])

    def release(self, model: str, timeout: float = 30) -> None:
        """Unload the model now instead of after Ollama's idle timeout, so transcription gets the memory back."""
        self._request("POST", "/api/generate", {"model": model, "keep_alive": 0}, timeout=timeout)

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
            if REPEATED_TOKEN_ERROR in message:
                raise RunawayReply(message.strip()) from error
            raise OllamaUnavailable(f"Ollama: {message.strip() or error.reason}") from error
        except (urllib.error.URLError, OSError) as error:
            raise OllamaUnavailable(str(error)) from error


def _reply_tokens_allowed(prompt: str) -> int:
    return max(MIN_REPLY_TOKENS_ALLOWED, REPLY_TOKENS_ALLOWED_PER_PROMPT_CHARACTER * len(prompt))


def _characters_of_bytes(spelled_out: re.Match) -> str:
    try:
        return bytes.fromhex(re.sub("<0x|>", "", spelled_out.group())).decode("utf-8")
    except UnicodeDecodeError:
        return spelled_out.group()


class _ThinkNotSupported(Exception):
    """The model has no thinking switch, so the request must go without one."""
