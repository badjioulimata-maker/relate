"""Interactive CLI setup wizard and minimal stdlib .env loader for Relate LLM mode.

Zero external dependencies: uses only Python's standard library (`getpass`, `os`, `sys`).
API keys are always read via `getpass`, never echoed, and never printed or logged.
"""

from __future__ import annotations

import getpass
import os
import sys
from pathlib import Path
from typing import Any, Callable, Iterable

from agent.cli_ui import Style, box_header
from agent.llm_client import (
    DEFAULT_GEMINI_BASE_URL,
    DEFAULT_GEMINI_MODEL,
    DEFAULT_GROQ_BASE_URL,
    DEFAULT_GROQ_MODEL,
    DEFAULT_OLLAMA_BASE_URL,
    DEFAULT_OLLAMA_MODEL,
    DEFAULT_OPENAI_BASE_URL,
    DEFAULT_OPENAI_MODEL,
    LLMConfig,
    _is_local_url,
    _resolve_max_tokens,
    _resolve_timeout,
)

REPO_ROOT = Path(__file__).resolve().parent.parent

_MANAGED_LLM_KEYS = (
    "GEMINI_API_KEY",
    "OPENAI_API_KEY",
    "GROQ_API_KEY",
    "LLM_BASE_URL",
    "LLM_API_KEY",
    "LLM_MODEL",
)


def parse_dotenv_lines(lines: Iterable[str]) -> dict[str, str]:
    """Parse KEY=VALUE pairs from .env lines (comments, blank lines, quotes, export)."""
    parsed: dict[str, str] = {}
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        if not key or not all(ch.isalnum() or ch == "_" for ch in key):
            continue
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        parsed[key] = val
    return parsed


def load_dotenv(env_path: str | Path | None = None, *, override: bool = False) -> dict[str, str]:
    """Load variables from .env into os.environ without overwriting existing vars by default."""
    path = Path(env_path) if env_path is not None else (REPO_ROOT / ".env")
    if not path.is_file():
        return {}
    try:
        content = path.read_text(encoding="utf-8")
    except OSError:
        return {}
    values = parse_dotenv_lines(content.splitlines())
    for key, val in values.items():
        if override or key not in os.environ:
            os.environ[key] = val
    return values


def _format_env_value(value: str) -> str:
    if any(ch in value for ch in (" ", "\t", "#", '"', "'")):
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        return f'"{escaped}"'
    return value


def save_dotenv(
    env_path: str | Path,
    updates: dict[str, str],
    *,
    clear_keys: Iterable[str] = (),
) -> Path:
    """Upsert keys in .env while preserving unrelated lines, and restrict file mode to 0600."""
    path = Path(env_path)
    existing_lines: list[str] = []
    if path.is_file():
        existing_lines = path.read_text(encoding="utf-8").splitlines()

    clear_set = set(clear_keys)
    remaining_updates = dict(updates)
    out_lines: list[str] = []

    for raw_line in existing_lines:
        stripped = raw_line.strip()
        check = stripped[len("export ") :].strip() if stripped.startswith("export ") else stripped
        if check and not check.startswith("#") and "=" in check:
            key = check.split("=", 1)[0].strip()
            if key in remaining_updates:
                out_lines.append(f"{key}={_format_env_value(remaining_updates.pop(key))}")
                continue
            if key in clear_set:
                continue
        out_lines.append(raw_line)

    for key, val in remaining_updates.items():
        out_lines.append(f"{key}={_format_env_value(val)}")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    if os.name == "posix":
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    return path


def is_interactive_stdin(stream: Any = None) -> bool:
    """Return True only when stdin is attached to an interactive terminal."""
    target = sys.stdin if stream is None else stream
    return bool(target is not None and hasattr(target, "isatty") and target.isatty())


def _prompt_with_default(
    label: str,
    default: str,
    input_fn: Callable[[str], str],
) -> str:
    raw = input_fn(f"{label} [{default}]: ").strip()
    return raw or default


def run_setup_wizard(
    env_path: str | Path | None = None,
    *,
    timeout: float | None = None,
    input_fn: Callable[[str], str] = input,
    getpass_fn: Callable[[str], str] = getpass.getpass,
    output_fn: Callable[[str], None] = print,
) -> LLMConfig | None:
    """Run an interactive CLI wizard to configure an LLM provider without printing secrets."""
    target_env = Path(env_path) if env_path is not None else (REPO_ROOT / ".env")

    st = Style()
    output_fn("")
    for line in box_header(
        "LLM AGENT SETUP",
        "Keys are read via getpass (hidden), never logged, and ignored by Git",
        style=st,
    ):
        output_fn(line)
    output_fn("  1. Google Gemini")
    output_fn("  2. OpenAI")
    output_fn("  3. Groq")
    output_fn("  4. Other OpenAI-compatible endpoint")
    output_fn("  5. Local Ollama (no API key required)")
    output_fn("  0. Continue in offline deterministic mode")
    output_fn("")

    try:
        choice = input_fn("Provider [1-5, or 0 for deterministic]: ").strip()
    except (EOFError, KeyboardInterrupt):
        output_fn("\nSetup cancelled; falling back to deterministic mode.")
        return None

    if choice in ("", "0"):
        return None

    env_updates: dict[str, str] = {}
    base_url = ""
    api_key = ""
    model = ""

    try:
        if choice == "1":
            api_key = getpass_fn("Google Gemini API key (hidden): ").strip()
            if not api_key:
                output_fn("Empty API key; falling back to deterministic mode.")
                return None
            model = _prompt_with_default("Model", DEFAULT_GEMINI_MODEL, input_fn)
            base_url = DEFAULT_GEMINI_BASE_URL
            env_updates = {"GEMINI_API_KEY": api_key, "LLM_MODEL": model}

        elif choice == "2":
            api_key = getpass_fn("OpenAI API key (hidden): ").strip()
            if not api_key:
                output_fn("Empty API key; falling back to deterministic mode.")
                return None
            model = _prompt_with_default("Model", DEFAULT_OPENAI_MODEL, input_fn)
            base_url = DEFAULT_OPENAI_BASE_URL
            env_updates = {"OPENAI_API_KEY": api_key, "LLM_MODEL": model}

        elif choice == "3":
            api_key = getpass_fn("Groq API key (hidden): ").strip()
            if not api_key:
                output_fn("Empty API key; falling back to deterministic mode.")
                return None
            model = _prompt_with_default("Model", DEFAULT_GROQ_MODEL, input_fn)
            base_url = DEFAULT_GROQ_BASE_URL
            env_updates = {"GROQ_API_KEY": api_key, "LLM_MODEL": model}

        elif choice == "4":
            base_url = input_fn("Endpoint base URL (e.g. https://api.example.com/v1): ").strip()
            if not base_url:
                output_fn("Empty base URL; falling back to deterministic mode.")
                return None
            is_local = _is_local_url(base_url)
            default_model = DEFAULT_OLLAMA_MODEL if is_local else DEFAULT_OPENAI_MODEL
            model = _prompt_with_default("Model", default_model, input_fn)
            key_prompt = (
                "API key (hidden, leave empty if not required): "
                if is_local
                else "API key (hidden): "
            )
            api_key = getpass_fn(key_prompt).strip()
            if not api_key and not is_local:
                output_fn("Empty API key for remote endpoint; falling back to deterministic mode.")
                return None
            if not api_key and is_local:
                api_key = "local"
            env_updates = {"LLM_BASE_URL": base_url.rstrip("/"), "LLM_MODEL": model}
            if api_key and api_key != "local":
                env_updates["LLM_API_KEY"] = api_key

        elif choice == "5":
            base_url = _prompt_with_default("Ollama base URL", DEFAULT_OLLAMA_BASE_URL, input_fn)
            model = _prompt_with_default("Model", DEFAULT_OLLAMA_MODEL, input_fn)
            api_key = "local"
            env_updates = {"LLM_BASE_URL": base_url.rstrip("/"), "LLM_MODEL": model}

        else:
            output_fn(f"Unknown option '{choice}'; falling back to deterministic mode.")
            return None

        save_ans = input_fn("Save configuration to .env for future runs? [Y/n]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        output_fn("\nSetup cancelled; falling back to deterministic mode.")
        return None

    if save_ans in ("", "y", "yes"):
        clear_keys = [k for k in _MANAGED_LLM_KEYS if k not in env_updates]
        save_dotenv(target_env, env_updates, clear_keys=clear_keys)
        output_fn(f"Saved LLM configuration to {target_env.name} (ignored by Git).")
    else:
        output_fn("Using LLM configuration in memory for this run only.")

    is_local = _is_local_url(base_url)
    return LLMConfig(
        base_url=base_url.rstrip("/"),
        api_key=api_key,
        model=model,
        timeout=_resolve_timeout(timeout, 120.0 if is_local else 45.0),
        temperature=0.0,
        max_tokens=_resolve_max_tokens(),
    )
