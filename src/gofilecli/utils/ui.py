"""Modern TUI engine & terminal helpers: arrow-key menus, styled headers, progress bar."""
from __future__ import annotations

import os
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Generator

import pyperclip
from prompt_toolkit.application import Application
from prompt_toolkit.formatted_text import HTML
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout import HSplit, Layout, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.styles import Style
from rich import box
from rich.align import Align
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
)
from rich.table import Table
from rich.text import Text

console = Console()

_MENU_STYLE = Style.from_dict({
    "title":      "bold ansicyan",
    "pointer":    "bold ansibrightcyan",
    "selected":   "bold ansiwhite bg:#0f3a4a",
    "normal":     "ansiwhite",
    "desc":       "ansibrightblack",
    "desc-sel":   "ansicyan bg:#0f3a4a",
    "hotkey":     "ansibrightcyan",
    "footer":     "ansibrightblack",
    "footer-key": "bold ansicyan",
})


@dataclass(frozen=True)
class MenuOption:
    key: str
    label: str
    description: str = ""
    value: str = ""


class Colors:
    Bl    = "\033[30m"
    Re    = "\033[1;31m"
    Gr    = "\033[1;32m"
    Ye    = "\033[1;33m"
    Blu   = "\033[1;34m"
    Mage  = "\033[1;35m"
    Cy    = "\033[1;36m"
    Wh    = "\033[1;37m"
    Reset = "\033[0m"


def clear() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def pause(message: str = "Press Enter to continue...") -> None:
    console.print(f"\n[dim]{message}[/]", end="")
    input()


def copy_link(link: str) -> None:
    pyperclip.copy(link)


def format_size(size: int | float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} PB"


def render_brand_header(
    section: str,
    badges: list[tuple[str, str, str]] | None = None,
    width: int = 98,
) -> None:
    """
    Render a sleek modern header with an ASCII cloud-upload icon,
    block-art GoFileCLI logo, and live status bar.
    """
    clear()
    panel_width = min(width, max(60, console.width - 2))

    icon_lines = [
        "   [bright_cyan]   ▄▄▄▄▄   [/]",
        "   [bright_cyan] ▄███████▄ [/]",
        "   [cyan]████▀▲▀████[/]",
        "   [dim cyan] ▀▀▀ █ ▀▀▀ [/]",
    ]

    logo_lines = [
        "[bold bright_cyan] ██████╗  ██████╗ ███████╗██╗██╗     ███████╗[/] [bold white] ██████╗██╗     ██╗[/]",
        "[bold bright_cyan]██╔════╝ ██╔═══██╗██╔════╝██║██║     ██╔════╝[/] [bold white]██╔════╝██║     ██║[/]",
        "[bold cyan]██║  ███╗██║   ██║█████╗  ██║██║     █████╗  [/] [bold white]██║     ██║     ██║[/]",
        "[bold cyan]╚██████╔╝╚██████╔╝██║     ██║███████╗███████╗[/] [bold white]╚██████╗███████╗██║[/]",
    ]

    hero = Table.grid(padding=(0, 1))
    hero.add_column(justify="center", no_wrap=True)
    hero.add_column(justify="left", no_wrap=True)
    for ic, lg in zip(icon_lines, logo_lines):
        hero.add_row(ic, lg)

    status_bar = Table.grid(expand=True)
    status_bar.add_column(justify="left")
    status_bar.add_column(justify="right")

    left_info = Text()
    left_info.append("  v2.0.0", style="bold cyan")
    left_info.append("  │  ", style="dim")
    left_info.append(section, style="bold white")

    badge_text = Text()
    if badges:
        for i, (lbl, val, color) in enumerate(badges):
            if i > 0:
                badge_text.append("  •  ", style="dim")
            if lbl:
                badge_text.append(f"{lbl}: ", style="dim white")
            badge_text.append(val, style=f"bold {color}")

    status_bar.add_row(left_info, badge_text)

    container = Table.grid(expand=True)
    container.add_row(Align.center(hero))
    container.add_row(Text(" "))
    container.add_row(status_bar)

    console.print()
    console.print(
        Align.center(
            Panel(
                container,
                box=box.ROUNDED,
                border_style="bright_cyan",
                width=panel_width,
                padding=(1, 2),
            )
        )
    )


# Backward-compatible alias
def render_header(
    title: str,
    subtitle: str | None = None,
    border_style: str = "cyan",
    status_badges: list[str] | None = None,
) -> None:
    render_brand_header(section=title)


def interactive_select(
    options: list[MenuOption],
    *,
    title: str | None = None,
    allow_back: bool = True,
    initial_index: int = 0,
) -> str | None:
    """
    Render an interactive arrow-key menu using prompt_toolkit.

    Supports: Up/Down, j/k, Enter, number/hotkey quick-select, Esc/q (if allow_back).
    Returns the chosen option's `key` (or `value` if set), or None if cancelled.
    """
    if not options:
        return None

    selected_idx = [max(0, min(initial_index, len(options) - 1))]
    result: list[str | None] = [None]
    hotkey_map = {opt.key.lower(): i for i, opt in enumerate(options) if opt.key}

    def _get_formatted_text():
        lines: list[tuple[str, str]] = []
        if title:
            lines.append(("class:title", f"  {title}\n\n"))

        max_label = max(len(opt.label) for opt in options) + 2
        for i, opt in enumerate(options):
            is_sel = i == selected_idx[0]
            row_style = "class:selected" if is_sel else "class:normal"
            desc_style = "class:desc-sel" if is_sel else "class:desc"

            if is_sel:
                lines.append(("class:pointer", "  ❯ "))
            else:
                lines.append(("class:normal", "    "))

            key_hint = f"[{opt.key}] " if opt.key else ""
            lines.append(("class:hotkey" if not is_sel else row_style, key_hint))
            padded_label = opt.label.ljust(max_label)
            lines.append((row_style, padded_label))

            if opt.description:
                lines.append((desc_style, f"  {opt.description} "))
            lines.append(("", "\n"))

        lines.append(("", "\n"))
        footer_parts = [
            ("class:footer-key", "  ↑/↓"),
            ("class:footer", " Move   "),
            ("class:footer-key", "Enter"),
            ("class:footer", " Select   "),
        ]
        if hotkey_map:
            footer_parts.extend([
                ("class:footer-key", "1-9"),
                ("class:footer", " Quick Jump   "),
            ])
        if allow_back:
            footer_parts.extend([
                ("class:footer-key", "Esc / q"),
                ("class:footer", " Back"),
            ])
        lines.extend(footer_parts)
        return lines

    kb = KeyBindings()

    @kb.add("up")
    @kb.add("k")
    def _up(event) -> None:
        selected_idx[0] = (selected_idx[0] - 1) % len(options)

    @kb.add("down")
    @kb.add("j")
    def _down(event) -> None:
        selected_idx[0] = (selected_idx[0] + 1) % len(options)

    @kb.add("enter")
    def _enter(event) -> None:
        opt = options[selected_idx[0]]
        result[0] = opt.value or opt.key
        event.app.exit()

    if allow_back:
        @kb.add("escape")
        @kb.add("q")
        def _back(event) -> None:
            result[0] = None
            event.app.exit()

    @kb.add("c-c")
    def _ctrl_c(event) -> None:
        result[0] = None
        event.app.exit(exception=KeyboardInterrupt)

    for hk, idx in hotkey_map.items():
        if hk == "q" and allow_back:
            continue

        def _make_handler(target_idx: int):
            def _handler(event) -> None:
                opt = options[target_idx]
                result[0] = opt.value or opt.key
                event.app.exit()
            return _handler

        kb.add(hk)(_make_handler(idx))

    control = FormattedTextControl(_get_formatted_text, focusable=True, show_cursor=False)
    layout = Layout(HSplit([Window(content=control, always_hide_cursor=True)]))
    app: Application[None] = Application(
        layout=layout,
        key_bindings=kb,
        style=_MENU_STYLE,
        full_screen=False,
    )
    app.run()
    return result[0]


# ── Upload progress bar ───────────────────────────────────────────────────────

class _ProgressFile:
    """File-like wrapper that advances a Rich progress task on every read."""

    def __init__(self, file_obj, progress: Progress, task, total_size: int) -> None:
        self._file       = file_obj
        self._progress   = progress
        self._task       = task
        self._total_size = total_size
        self._chunk_size = 8192

    def __len__(self) -> int:
        return self._total_size

    def read(self, size: int = -1) -> bytes:
        chunk = self._file.read(size)
        if chunk:
            self._progress.update(self._task, advance=len(chunk))
        return chunk

    def __getattr__(self, name: str):
        return getattr(self._file, name)

    def __iter__(self):
        return self

    def __next__(self) -> bytes:
        chunk = self.read(self._chunk_size)
        if not chunk:
            raise StopIteration
        return chunk

    def close(self) -> None:
        self._file.close()


@contextmanager
def upload_progress_bar(
    file_obj,
    file_name: str,
    total_size: int,
) -> Generator[_ProgressFile, None, None]:
    with Progress(
        SpinnerColumn(),
        TextColumn("[bold cyan]Uploading[/] [white]{task.fields[file_name]}[/]"),
        BarColumn(bar_width=None, complete_style="bright_cyan", finished_style="green"),
        "[progress.percentage]{task.percentage:>3.0f}%",
        "•",
        DownloadColumn(),
        "•",
        TransferSpeedColumn(),
        "•",
        TimeRemainingColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("upload", total=total_size, file_name=file_name)
        yield _ProgressFile(file_obj, progress, task, total_size)
