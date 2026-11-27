"""Interactive upload screen."""
from __future__ import annotations

import os
from time import sleep
from typing import Any

from prompt_toolkit import prompt
from prompt_toolkit.completion import PathCompleter
from rich import box
from rich.align import Align
from rich.panel import Panel
from rich.table import Table

from gofilecli.lib.config import Config
from gofilecli.lib.db import Database
from gofilecli.lib.gofile import Gofile, GofileError
from gofilecli.utils.notify import send_notification
from gofilecli.utils.qr import render_qr_code
from gofilecli.utils.ui import (
    MenuOption,
    console,
    copy_link,
    format_size,
    interactive_select,
    pause,
    render_brand_header,
)


class UploadFile:
    def __init__(self, db: Database) -> None:
        self.db = db
        self.config = Config()
        self.token = self.config.get_token()
        self.auto_save = self.config.get_auto_save()
        self.gofile_client = Gofile(token=self.token)

    def get_file_path(self) -> str:
        completer = PathCompleter(expanduser=True)
        return prompt("  Path (drag & drop or Tab to complete, empty to cancel): ", completer=completer)

    def show(self) -> None:
        if not self.api_check():
            pause("Press Enter to return to main menu...")
            return

        while True:
            self.render_header()
            path = self.get_file_path().strip().strip('"').strip("'")

            if not path:
                return

            path_type = self.check_path(path)
            if path_type is None:
                console.print(Panel(f"[bold red]Invalid path:[/] {path}", border_style="red", box=box.ROUNDED))
                pause("Press Enter to try again...")
                continue

            try:
                if path_type == "file":
                    data: Any = self.gofile_client.upload_file(path)
                elif path_type == "directory":
                    if not (self.token and self.config.get_account_status() == "active"):
                        console.print(
                            Panel(
                                "[bold red]Directory upload requires an active account with a valid API token.[/]",
                                border_style="red",
                                box=box.ROUNDED,
                            )
                        )
                        pause("Press Enter to return...")
                        return
                    data = self.gofile_client.upload_folder(path)
                else:
                    return
            except (GofileError, OSError) as exc:
                console.print(Panel(f"[bold red]Upload failed:[/] {exc}", border_style="red", box=box.ROUNDED))
                pause("Press Enter to return...")
                return

            saved = False
            if self.auto_save:
                saved = self.save_uploaded_data_core(data, path, path_type)

            target = data[0] if (path_type == "directory" and isinstance(data, list) and data) else data
            link = target.get("downloadPage", "") if isinstance(target, dict) else ""
            auto_copied = False
            if link and self.config.get_auto_copy():
                copy_link(link)
                auto_copied = True

            if self.config.get_notifications() and link:
                send_notification("GoFileCLI Upload Complete", f"{target.get('name', 'File')} uploaded!")

            self._render_upload_summary(data, path_type, saved, auto_copied=auto_copied)
            again = self.show_download_options(data)
            if not again:
                return

    def _render_upload_summary(
        self,
        data: Any,
        path_type: str,
        saved: bool,
        auto_copied: bool = False,
    ) -> None:
        target = data[0] if (path_type == "directory" and isinstance(data, list) and data) else data
        if not isinstance(target, dict):
            return

        summary = Table(show_header=False, box=None, padding=(0, 1))
        summary.add_column("Field", style="bold cyan")
        summary.add_column("Value", style="white")

        label = "Directory" if path_type == "directory" else "File"
        summary.add_row(f"{label} Name", target.get("name", "N/A"))
        if path_type == "file" and "size" in target:
            summary.add_row("Size", format_size(target["size"]))
        elif path_type == "directory" and isinstance(data, list):
            summary.add_row("Files Uploaded", str(len(data)))
        summary.add_row("Download Link", f"[bold green underline]{target.get('downloadPage', 'N/A')}[/]")
        summary.add_row("History Saved", "[green]Yes[/]" if saved else "[yellow]No[/]")
        if auto_copied:
            summary.add_row("Clipboard", "[green]✓ Auto-copied![/]")

        console.print()
        console.print(
            Align.center(
                Panel(
                    summary,
                    title="[bold green]✓ Upload Complete[/]",
                    box=box.ROUNDED,
                    border_style="green",
                    width=98,
                )
            )
        )
        console.print()

    def save_uploaded_data_core(self, data: Any, path: str, upload_type: str) -> bool:
        if upload_type == "file" and isinstance(data, dict):
            return self.save_uploaded_data_to_db(data, path)
        if upload_type == "directory" and isinstance(data, list):
            return all(self.save_uploaded_data_to_db(file_data, path) for file_data in data)
        return False

    @staticmethod
    def check_path(path: str) -> str | None:
        if os.path.isfile(path):
            return "file"
        if os.path.isdir(path):
            return "directory"
        return None

    Check_path = check_path

    def render_header(self) -> None:
        status = self.config.get_account_status()
        badges = [
            ("Account", "● Active" if status == "active" else "○ Guest", "green" if status == "active" else "yellow"),
            ("Auto-Save", "ON" if self.auto_save else "OFF", "cyan" if self.auto_save else "red"),
            ("Auto-Copy", "ON" if self.config.get_auto_copy() else "OFF", "cyan" if self.config.get_auto_copy() else "dim"),
        ]
        render_brand_header("Upload File / Folder", badges=badges)
        console.print(
            Align.center(
                Panel(
                    "[dim]Drag & drop a file/folder or type a path (Tab to autocomplete). Empty line to go back.[/]",
                    box=box.ROUNDED,
                    border_style="dim cyan",
                    width=98,
                )
            )
        )
        console.print()

    def save_uploaded_data_to_db(self, data: dict[str, Any], path: str) -> bool:
        if data and "downloadPage" in data:
            self.db.insert_file(
                download_link=data["downloadPage"],
                orginal_path=path,
                gofile_id=data.get("parentFolder", ""),
                file_name=data.get("name", os.path.basename(path)),
                file_type=data.get("mimetype", "unknown"),
                size=data.get("size", 0),
            )
            return True
        return False

    def api_check(self) -> bool:
        with console.status("[bold cyan]Connecting to GoFile API...[/]", spinner="dots"):
            ok = self.gofile_client.check_api()
        if not ok:
            console.print(Panel("[bold red]GoFile API is currently unreachable.[/]", border_style="red", box=box.ROUNDED))
            return False
        return True

    def show_download_options(self, data: Any) -> bool:
        target = data[0] if isinstance(data, list) and data else data
        if not isinstance(target, dict) or "downloadPage" not in target:
            return False

        options = [
            MenuOption("1", "Copy Download Link", "Copy URL to clipboard"),
            MenuOption("2", "Show QR Code", "Scan from your phone to download"),
            MenuOption("3", "Upload Another", "Start another upload"),
            MenuOption("4", "Back to Main Menu", "Return to dashboard"),
        ]
        while True:
            choice = interactive_select(options, title="Next Action", allow_back=True)
            if choice == "1":
                copy_link(target["downloadPage"])
                console.print("\n  [bold green]✓ Download link copied to clipboard![/]")
                sleep(0.9)
                return False
            if choice == "2":
                console.print()
                render_qr_code(target["downloadPage"])
                pause()
            elif choice == "3":
                return True
            else:
                return False
