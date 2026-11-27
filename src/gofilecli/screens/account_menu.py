"""Interactive account login/logout and info screen."""
from __future__ import annotations

from time import sleep

from prompt_toolkit import prompt
from rich import box
from rich.align import Align
from rich.panel import Panel
from rich.table import Table

from gofilecli.lib.config import Config
from gofilecli.lib.db import Database
from gofilecli.lib.gofile import Gofile, GofileError
from gofilecli.utils.ui import MenuOption, console, interactive_select, pause, render_brand_header


class AccountMenu:
    def __init__(self, db: Database) -> None:
        self.db = db
        self.config = Config()

    def show(self) -> None:
        while True:
            token = self.config.get_token()
            is_active = self.config.get_account_status() == "active" and token is not None
            badges = [
                ("Status", "● Active" if is_active else "○ Guest", "green" if is_active else "yellow"),
            ]
            render_brand_header("Account", badges=badges)
            console.print()

            if is_active and token:
                masked = f"{token[:4]}...{token[-4:]}" if len(token) > 10 else "****"
                console.print(
                    Align.center(
                        Panel(
                            f"[bold green]Logged In[/]  •  Token: [cyan]{masked}[/]",
                            box=box.ROUNDED,
                            border_style="green",
                            width=72,
                        )
                    )
                )
                console.print()

                options = [
                    MenuOption("1", "Fetch Live Account Info", "Query GoFile API for email, tier & storage"),
                    MenuOption("2", "Logout (Remove Token)", "Clear saved token and switch to Guest"),
                    MenuOption("3", "Back to Main Menu", "Return to dashboard"),
                ]
                choice = interactive_select(options, title="Account Actions", allow_back=True)
                if choice == "1":
                    self._show_live_account_info(token)
                elif choice == "2":
                    self.config.remove_token()
                    console.print("\n  [bold green]✓ Logged out successfully![/]")
                    sleep(0.9)
                else:
                    return
            else:
                console.print(
                    Align.center(
                        Panel(
                            "[bold yellow]Guest Mode[/]  •  [dim]No API token configured[/]",
                            box=box.ROUNDED,
                            border_style="yellow",
                            width=72,
                        )
                    )
                )
                console.print()

                options = [
                    MenuOption("1", "Login (Set API Token)", "Save your GoFile token & activate account"),
                    MenuOption("2", "Back to Main Menu", "Return to dashboard"),
                ]
                choice = interactive_select(options, title="Account Actions", allow_back=True)
                if choice == "1":
                    new_token = prompt("\n  Enter your GoFile API token: ", is_password=True).strip()
                    try:
                        self.config.add_token(new_token)
                        console.print("  [bold green]✓ Token saved and account activated![/]")
                    except ValueError as exc:
                        console.print(f"  [bold red]{exc}[/]")
                    sleep(1.0)
                else:
                    return

    @staticmethod
    def _show_live_account_info(token: str) -> None:
        try:
            with console.status("[bold cyan]Fetching account details from GoFile...[/]", spinner="dots"):
                with Gofile(token=token) as client:
                    info = client.get_account_info()
            info_table = Table(show_header=False, box=box.SIMPLE, border_style="green")
            info_table.add_column("Field", style="bold cyan")
            info_table.add_column("Value", style="white")
            for key in ("id", "email", "tier", "totalSize", "totalCount"):
                if key in info:
                    info_table.add_row(key, str(info[key]))
            console.print()
            console.print(
                Align.center(Panel(info_table, title="Live GoFile Account", box=box.ROUNDED, border_style="green", width=72))
            )
        except GofileError as exc:
            console.print(f"\n  [bold red]Could not fetch account info:[/] {exc}")
        pause()
