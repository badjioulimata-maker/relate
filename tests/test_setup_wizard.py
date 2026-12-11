"""Tests for the interactive CLI LLM setup wizard and stdlib .env parser."""

from __future__ import annotations

import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from agent.investigate import run_investigation
from agent.llm_client import (
    DEFAULT_GEMINI_BASE_URL,
    DEFAULT_GEMINI_MODEL,
    DEFAULT_OLLAMA_BASE_URL,
    DEFAULT_OLLAMA_MODEL,
    resolve_llm_config,
)
from agent.setup_wizard import (
    is_interactive_stdin,
    load_dotenv,
    parse_dotenv_lines,
    run_setup_wizard,
    save_dotenv,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestSetupWizardAndDotenv(unittest.TestCase):
    def test_parse_and_load_dotenv_preserves_existing_env(self) -> None:
        raw = [
            "# comment line",
            "",
            "GEMINI_API_KEY='secret-from-file'",
            'export LLM_MODEL="gemini-custom"',
            "UNQUOTED_VAL=hello_world",
            "MALFORMED_LINE_WITHOUT_EQUALS",
        ]
        parsed = parse_dotenv_lines(raw)
        self.assertEqual(parsed["GEMINI_API_KEY"], "secret-from-file")
        self.assertEqual(parsed["LLM_MODEL"], "gemini-custom")
        self.assertEqual(parsed["UNQUOTED_VAL"], "hello_world")
        self.assertNotIn("MALFORMED_LINE_WITHOUT_EQUALS", parsed)

        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text("\n".join(raw) + "\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "already-set"}, clear=True):
                load_dotenv(env_file, override=False)
                self.assertEqual(os.environ["GEMINI_API_KEY"], "already-set")
                self.assertEqual(os.environ["LLM_MODEL"], "gemini-custom")

    def test_wizard_gemini_saves_dotenv_with_0600_and_never_prints_key(self) -> None:
        secret = "test-gemini-secret-key-xyz"
        answers = iter(["1", "", "y"])  # 1=Gemini, Enter=default model, y=save .env
        printed: list[str] = []

        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text("KEEP_ME=1\n", encoding="utf-8")

            cfg = run_setup_wizard(
                env_path=env_file,
                input_fn=lambda _prompt: next(answers),
                getpass_fn=lambda _prompt: secret,
                output_fn=printed.append,
            )

            self.assertIsNotNone(cfg)
            assert cfg is not None
            self.assertEqual(cfg.base_url, DEFAULT_GEMINI_BASE_URL)
            self.assertEqual(cfg.model, DEFAULT_GEMINI_MODEL)
            self.assertEqual(cfg.api_key, secret)
            self.assertFalse(any(secret in line for line in printed))

            content = env_file.read_text(encoding="utf-8")
            self.assertIn("KEEP_ME=1", content)
            self.assertIn(f"GEMINI_API_KEY={secret}", content)
            if os.name == "posix":
                mode = stat.S_IMODE(env_file.stat().st_mode)
                self.assertEqual(mode, 0o600)

            # Second run reloads directly from .env via load_dotenv + resolve_llm_config
            with mock.patch.dict(os.environ, {}, clear=True):
                load_dotenv(env_file)
                reloaded = resolve_llm_config()
                self.assertIsNotNone(reloaded)
                assert reloaded is not None
                self.assertEqual(reloaded.api_key, secret)
                self.assertEqual(reloaded.model, DEFAULT_GEMINI_MODEL)

    def test_wizard_ollama_in_memory_only_and_custom_endpoint(self) -> None:
        # Local Ollama without saving to .env
        answers_ollama = iter(["5", "", "lfm3", "n"])
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            cfg = run_setup_wizard(
                env_path=env_file,
                input_fn=lambda _prompt: next(answers_ollama),
                getpass_fn=lambda _prompt: self.fail("Ollama must not prompt for an API key"),
                output_fn=lambda _msg: None,
            )
            self.assertIsNotNone(cfg)
            assert cfg is not None
            self.assertEqual(cfg.base_url, DEFAULT_OLLAMA_BASE_URL)
            self.assertEqual(cfg.model, "lfm3")
            self.assertEqual(cfg.api_key, "local")
            self.assertFalse(env_file.exists())

            # Custom OpenAI-compatible endpoint
            answers_custom = iter(["4", "https://api.example.com/v1/", "my-model", "n"])
            cfg2 = run_setup_wizard(
                env_path=env_file,
                input_fn=lambda _prompt: next(answers_custom),
                getpass_fn=lambda _prompt: "custom-secret",
                output_fn=lambda _msg: None,
            )
            self.assertIsNotNone(cfg2)
            assert cfg2 is not None
            self.assertEqual(cfg2.base_url, "https://api.example.com/v1")
            self.assertEqual(cfg2.model, "my-model")
            self.assertEqual(cfg2.api_key, "custom-secret")

    def test_no_prompt_when_non_interactive_or_flag_set(self) -> None:
        fake_non_tty = mock.Mock()
        fake_non_tty.isatty.return_value = False
        self.assertFalse(is_interactive_stdin(fake_non_tty))

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "report.md"
            with (
                mock.patch.dict(os.environ, {}, clear=True),
                mock.patch("agent.investigate.is_interactive_stdin", return_value=False),
                mock.patch("agent.investigate.run_setup_wizard") as mock_wizard,
            ):
                report = run_investigation(
                    verdicts_path=REPO_ROOT / "data/example/verdicts.json",
                    signals_path=REPO_ROOT / "data/example/signals.jsonl",
                    thresholds_path=REPO_ROOT / "config/thresholds.json",
                    db_path=REPO_ROOT / "data/example/example.rl",
                    out_path=out_path,
                    mode="llm",
                )
                mock_wizard.assert_not_called()
                self.assertIn("deterministic (fallback from llm)", report)

            # Even on a TTY, --no-prompt suppresses the wizard
            with (
                mock.patch.dict(os.environ, {}, clear=True),
                mock.patch("agent.investigate.is_interactive_stdin", return_value=True),
                mock.patch("agent.investigate.run_setup_wizard") as mock_wizard,
            ):
                report = run_investigation(
                    verdicts_path=REPO_ROOT / "data/example/verdicts.json",
                    signals_path=REPO_ROOT / "data/example/signals.jsonl",
                    thresholds_path=REPO_ROOT / "config/thresholds.json",
                    db_path=REPO_ROOT / "data/example/example.rl",
                    out_path=out_path,
                    mode="llm",
                    no_prompt=True,
                )
                mock_wizard.assert_not_called()
                self.assertIn("deterministic (fallback from llm)", report)

    def test_save_dotenv_clears_previous_provider_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            save_dotenv(env_file, {"OPENAI_API_KEY": "old-key", "OTHER": "keep"})
            save_dotenv(
                env_file,
                {"GEMINI_API_KEY": "new-key", "LLM_MODEL": DEFAULT_GEMINI_MODEL},
                clear_keys=("OPENAI_API_KEY",),
            )
            parsed = parse_dotenv_lines(env_file.read_text(encoding="utf-8").splitlines())
            self.assertNotIn("OPENAI_API_KEY", parsed)
            self.assertEqual(parsed["GEMINI_API_KEY"], "new-key")
            self.assertEqual(parsed["OTHER"], "keep")


if __name__ == "__main__":
    unittest.main()
