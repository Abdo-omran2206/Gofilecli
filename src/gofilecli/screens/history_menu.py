"""Interactive upload history browser with search, QR codes, cloud delete & export."""
from __future__ import annotations

from pathlib import Path
from time import sleep

from rich import box
from rich.align import Align
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from gofilecli.lib.config import Config
from gofilecli.lib.db import Database
from gofilecli.lib.gofile import Gofile, GofileError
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


class History:
    def __init__(self, db: Database) -> None:
        self.db = db
        self.config = Config()

    def show(self) -> None:
        query = ""
        while True:
            history = self.db.search_history(query) if query else self.db.get_history()
            badges = [("Showing", f"{len(history)} item(s)", "cyan")]
            if query:
                badges.append(("Filter", query, "yellow"))
            render_brand_header("Upload History", badges=badges)
            console.print()

            if not history and not query:
                console.print(
                    Align.center(
                        Panel(
                            "[bold yellow]No upload history found yet.[/]",
                            border_style="yellow",
                            box=box.ROUNDED,
                            width=98,
                        )
                    )
                )
                pause("Press Enter to return to the main menu...")
                return

            options: list[MenuOption] = [
                MenuOption("s", "Search / Filter", f"Current filter: '{query}'" if query else "Filter by file name or date"),
                MenuOption("e", "Export History", "Save history to .json or .csv"),
            ]
            for row in history:
                options.append(
                    MenuOption(
                        key="",
                        label=f"#{row[0]}  {row[1]}",
                        description=str(row[2]),
                        value=str(row[0]),
                    )
                )

            choice = interactive_select(
                options,
                title="Select an upload to inspect, or Search / Export (Esc/q to go back)",
                allow_back=True,
            )
            if choice is None:
                return
            if choice == "s":
                query = Prompt.ask("\n  [bold cyan]Search query (empty to clear filter)[/]", default="").strip()
            elif choice == "e":
                out_path = Prompt.ask("\n  [bold cyan]Export path[/]", default="gofile_history.json").strip()
                if out_path:
                    saved = self.db.export_history(Path(out_path))
                    console.print(f"  [bold green]✓ Exported to:[/] {saved.resolve()}")
                    sleep(1.2)
            else:
                self.view_details(choice)

    def view_details(self, number: int | str) -> None:
        data = self.db.get_history_of_file(number)
        if not data:
            console.print(f"[bold yellow]No entry found with ID #{number}.[/]")
            sleep(1.0)
            return

        row = data[0]
        while True:
            render_brand_header(f"File Details — #{row[0]}")
            console.print()

            details = Table(show_header=False, box=box.SIMPLE, border_style="cyan", padding=(0, 1))
            details.add_column("Property", style="bold cyan")
            details.add_column("Value", style="white")
            details.add_row("File ID", str(row[0]))
            details.add_row("File Name", str(row[1]))
            details.add_row("Original Path", str(row[2]))
            details.add_row("Folder ID", str(row[3]))
            details.add_row("Download Link", f"[bold green underline]{row[4]}[/]")
            details.add_row("Size", format_size(row[5]))
            details.add_row("File Type", str(row[6]))
            details.add_row("Created At", str(row[7]))

            console.print(Align.center(Panel(details, box=box.ROUNDED, border_style="cyan", width=98)))
            console.print()

            actions = [
                MenuOption("1", "Copy Download Link", "Copy link to clipboard"),
                MenuOption("2", "Show QR Code", "Scan link from your phone"),
                MenuOption("3", "Delete Local Record", "Remove from local history only"),
                MenuOption("4", "Delete from GoFile Cloud", "Remove from GoFile servers + local history"),
                MenuOption("5", "Back to History", "Return to upload list"),
            ]
            selector = interactive_select(actions, title="Actions", allow_back=True)

            if selector == "1":
                copy_link(row[4])
                console.print("\n  [bold green]✓ Download link copied to clipboard![/]")
                sleep(1.0)
            elif selector == "2":
                console.print()
                render_qr_code(row[4])
                pause()
            elif selector == "3":
                if Confirm.ask(f"\n  [bold red]Delete '{row[1]}' (#{number}) from local history?[/]", default=False):
                    self.db.delete_file_from_history(number)
                    console.print("  [bold green]✓ Entry deleted.[/]")
                    sleep(0.9)
                    return
            elif selector == "4":
                token = self.config.get_token()
                if not token:
                    console.print("\n  [bold yellow]An API token is required to delete from GoFile Cloud.[/]")
                    sleep(1.2)
                    continue
                if Confirm.ask(f"\n  [bold red]Delete folder '{row[3]}' from GoFile Cloud AND local history?[/]", default=False):
                    try:
                        with Gofile(token=token) as client:
                            client.delete_contents([str(row[3])])
                        self.db.delete_file_from_history(number)
                        console.print("  [bold green]✓ Deleted from GoFile Cloud & local history![/]")
                        sleep(1.0)
                        return
                    except GofileError as exc:
                        console.print(f"  [bold red]Cloud delete failed:[/] {exc}")
                        pause()
            else:
                return
