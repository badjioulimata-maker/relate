"""Zero-dependency OpenAI-compatible HTTP client for bounded agent tool calling.

Supports local LFM models (Ollama / llama-server), Google Gemini OpenAI-compatible
endpoint, OpenAI, and Groq using Python's standard library (`urllib.request`).
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from agent.tools import TOOL_REGISTRY

DEFAULT_GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_OPENAI_BASE_URL = "https://api.openai.com/v1"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
DEFAULT_GROQ_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"
DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434/v1"
DEFAULT_OLLAMA_MODEL = "lfm"


class LLMClientError(RuntimeError):
    """Raised when an LLM API call fails (network, HTTP, timeout, or bad JSON)."""


@dataclass(frozen=True)
class LLMConfig:
    """Resolved connection parameters for an OpenAI-compatible chat endpoint."""

    base_url: str
    api_key: str
    model: str
    timeout: float = 45.0
    temperature: float = 0.0
    max_tokens: int = 4096


def _is_local_url(url: str) -> bool:
    lowered = url.lower()
    return (
        "localhost" in lowered
        or "127.0.0.1" in lowered
        or "0.0.0.0" in lowered
        or ":11434" in lowered
        or "://192.168." in lowered
        or "://10." in lowered
        or "://100." in lowered
    )


def _resolve_timeout(timeout: float | None, default_value: float) -> float:
    if timeout is not None:
        return float(timeout)
    env_timeout = os.getenv("LLM_TIMEOUT")
    if env_timeout:
        try:
            return float(env_timeout)
        except ValueError:
            pass
    return default_value


def _resolve_max_tokens(default_value: int = 4096) -> int:
    env_max = os.getenv("LLM_MAX_TOKENS")
    if env_max:
        try:
            return int(env_max)
        except ValueError:
            pass
    return default_value


def resolve_llm_config(
    base_url: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
    timeout: float | None = None,
) -> LLMConfig | None:
    """Resolve LLM configuration from explicit arguments or environment variables.

    Returns None when no provider is configured (triggering deterministic mode).
    """
    env_base = base_url or os.getenv("LLM_BASE_URL")
    env_model = model or os.getenv("LLM_MODEL")
    env_key = api_key or os.getenv("LLM_API_KEY")

    if env_base:
        is_local = _is_local_url(env_base)
        resolved_key = env_key or ("local" if is_local else "")
        if not resolved_key and not is_local:
            return None
        resolved_model = env_model or (DEFAULT_OLLAMA_MODEL if is_local else DEFAULT_OPENAI_MODEL)
        return LLMConfig(
            base_url=env_base.rstrip("/"),
            api_key=resolved_key,
            model=resolved_model,
            timeout=_resolve_timeout(timeout, 120.0 if is_local else 45.0),
            temperature=0.0,
            max_tokens=_resolve_max_tokens(),
        )

    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        return LLMConfig(
            base_url=DEFAULT_GEMINI_BASE_URL,
            api_key=gemini_key,
            model=env_model or DEFAULT_GEMINI_MODEL,
            timeout=_resolve_timeout(timeout, 45.0),
            temperature=0.0,
            max_tokens=_resolve_max_tokens(),
        )

    openai_key = os.getenv("OPENAI_API_KEY")
    if openai_key:
        return LLMConfig(
            base_url=DEFAULT_OPENAI_BASE_URL,
            api_key=openai_key,
            model=env_model or DEFAULT_OPENAI_MODEL,
            timeout=_resolve_timeout(timeout, 45.0),
            temperature=0.0,
            max_tokens=_resolve_max_tokens(),
        )

    groq_key = os.getenv("GROQ_API_KEY")
    if groq_key:
        return LLMConfig(
            base_url=DEFAULT_GROQ_BASE_URL,
            api_key=groq_key,
            model=env_model or DEFAULT_GROQ_MODEL,
            timeout=_resolve_timeout(timeout, 45.0),
            temperature=0.0,
            max_tokens=_resolve_max_tokens(),
        )

    return None


def build_openai_tool_specs() -> list[dict[str, Any]]:
    """Build concise OpenAI-format tool specs from the bounded TOOL_REGISTRY."""
    specs: list[dict[str, Any]] = []
    for name, meta in TOOL_REGISTRY.items():
        specs.append(
            {
                "type": "function",
                "function": {
                    "name": name,
                    "description": meta["description"],
                    "parameters": meta["parameters"],
                },
            }
        )
    return specs


class OpenAICompatibleClient:
    """Minimal stdlib HTTP client for `/chat/completions` with tool calling."""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config

    def chat_completions(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Send a chat completion request and return the parsed JSON response."""
        url = f"{self.config.base_url.rstrip('/')}/chat/completions"
        payload: dict[str, Any] = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
        }
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.config.timeout) as resp:
                raw = resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:300]
            raise LLMClientError(f"LLM HTTP {exc.code} from {url}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise LLMClientError(f"LLM connection failed for {url}: {exc}") from exc

        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise LLMClientError(f"Invalid JSON returned by LLM endpoint {url}: {exc}") from exc

        if not isinstance(data, dict) or not data.get("choices"):
            raise LLMClientError(f"Unexpected LLM response structure from {url}: missing choices.")
        return data
