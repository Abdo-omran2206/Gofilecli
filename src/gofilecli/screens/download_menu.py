"""Interactive GoFile link downloader screen."""
from __future__ import annotations

from pathlib import Path

from prompt_toolkit import prompt
from prompt_toolkit.completion import PathCompleter
from rich import box
from rich.align import Align
from rich.panel import Panel
from rich.prompt import Prompt

from gofilecli.lib.config import Config
from gofilecli.lib.gofile import Gofile, GofileError
from gofilecli.utils.notify import send_notification
from gofilecli.utils.ui import console, pause, render_brand_header


class DownloadMenu:
    def __init__(self) -> None:
        self.config = Config()

    def show(self) -> None:
        render_brand_header("Download from GoFile")
        console.print(
            Align.center(
                Panel(
                    "[dim]Paste a GoFile link (e.g. https://gofile.io/d/xxxxxx) or content ID. Leave empty to go back.[/]",
                    box=box.ROUNDED,
                    border_style="dim cyan",
                    width=98,
                )
            )
        )
        console.print()

        url_or_id = Prompt.ask("  [bold cyan]GoFile URL or ID[/]", default="").strip()
        if not url_or_id:
            return

        completer = PathCompleter(only_directories=True, expanduser=True)
        dest_dir = prompt("  Save to folder (default: current dir): ", completer=completer).strip() or "."
        password = prompt("  Password (leave empty if none): ", is_password=True).strip() or None

        with Gofile(token=self.config.get_token()) as client:
            try:
                downloaded = client.download_content(url_or_id, dest_dir=dest_dir, password=password)
            except (GofileError, OSError) as exc:
                console.print(Panel(f"[bold red]Download failed:[/] {exc}", border_style="red", box=box.ROUNDED))
                pause()
                return

        lines = "\n".join(f"  • [white]{Path(p).resolve()}[/]" for p in downloaded)
        console.print()
        console.print(
            Align.center(
                Panel(
                    f"[bold green]✓ Downloaded {len(downloaded)} file(s):[/]\n{lines}",
                    title="Download Complete",
                    box=box.ROUNDED,
                    border_style="green",
                    width=98,
                )
            )
        )
        if self.config.get_notifications():
            send_notification("GoFileCLI Download Complete", f"Downloaded {len(downloaded)} file(s)")
        pause()
