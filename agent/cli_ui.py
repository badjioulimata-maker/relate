"""Zero-dependency terminal UI styling helpers (ANSI colors + Unicode boxes + bars).

Uses only Python's standard library. Automatically emits ANSI colors on interactive
terminals (respecting NO_COLOR and FORCE_COLOR) and stays clean when piped.
"""

from __future__ import annotations

import os
import sys

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
BOLD_RED = "\033[1;31m"
BOLD_GREEN = "\033[1;32m"
BOLD_YELLOW = "\033[1;33m"
CYAN = "\033[36m"
BOLD_WHITE = "\033[1;97m"


def use_color(stream=None) -> bool:
    """Return True when ANSI colors should be enabled for the given output stream."""
    if os.getenv("NO_COLOR") is not None:
        return False
    if os.getenv("FORCE_COLOR"):
        return True
    target = sys.stdout if stream is None else stream
    return bool(target is not None and hasattr(target, "isatty") and target.isatty())


class Style:
    """Tiny conditional ANSI formatter."""

    def __init__(self, enabled: bool | None = None) -> None:
        self.enabled = use_color() if enabled is None else enabled

    def wrap(self, code: str, text: str) -> str:
        if not self.enabled:
            return text
        return f"{code}{text}{RESET}"

    def bold(self, text: str) -> str:
        return self.wrap(BOLD, text)

    def dim(self, text: str) -> str:
        return self.wrap(DIM, text)

    def red(self, text: str) -> str:
        return self.wrap(BOLD_RED, text)

    def green(self, text: str) -> str:
        return self.wrap(BOLD_GREEN, text)

    def yellow(self, text: str) -> str:
        return self.wrap(BOLD_YELLOW, text)

    def cyan(self, text: str) -> str:
        return self.wrap(CYAN, text)

    def title(self, text: str) -> str:
        return self.wrap(BOLD_WHITE, text)


def box_header(title: str, subtitle: str | None = None, *, width: int = 74, style: Style | None = None) -> list[str]:
    """Render a crisp rounded-corner Unicode header box."""
    st = style or Style()
    inner = width - 2
    top = st.dim("╭" + "─" * inner + "╮")
    pad_t = max(0, inner - len(title) - 2)
    mid = f"{st.dim('│')}  {st.title(title)}{' ' * pad_t}{st.dim('│')}"
    lines = [top, mid]
    if subtitle:
        sub_trim = subtitle[: inner - 2]
        pad_s = max(0, inner - len(sub_trim) - 2)
        lines.append(f"{st.dim('│')}  {st.dim(sub_trim)}{' ' * pad_s}{st.dim('│')}")
    lines.append(st.dim("╰" + "─" * inner + "╯"))
    return lines


def section_rule(label: str, *, width: int = 74, style: Style | None = None, accent: str = "yellow") -> str:
    """Render a clean section divider with an inline title."""
    st = style or Style()
    prefix = f"▸ {label} "
    fill_len = max(4, width - len(prefix))
    colored_label = (
        st.red(prefix)
        if accent == "red"
        else st.green(prefix)
        if accent == "green"
        else st.cyan(prefix)
        if accent == "cyan"
        else st.yellow(prefix)
    )
    return colored_label + st.dim("─" * fill_len)


def progress_bar(ratio: float, *, length: int = 24, color: str = "red", style: Style | None = None) -> str:
    """Render a crisp Unicode progress bar for benchmark rates."""
    st = style or Style()
    clamped = max(0.0, min(1.0, ratio))
    filled = int(round(clamped * length))
    empty = length - filled
    bar_filled = "█" * filled
    bar_empty = "░" * empty
    if color == "green":
        return st.green(bar_filled) + st.dim(bar_empty)
    return st.red(bar_filled) + st.dim(bar_empty)
