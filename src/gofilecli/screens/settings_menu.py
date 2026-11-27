"""Interactive settings screen with instant in-place toggles."""
from __future__ import annotations

import os
from time import sleep

from rich import box
from rich.align import Align
from rich.panel import Panel
from rich.prompt import Confirm

from gofilecli.lib.config import Config
from gofilecli.lib.db import Database
from gofilecli.utils.paths import get_app_data_dir
from gofilecli.utils.ui import MenuOption, console, interactive_select, pause, render_brand_header
from gofilecli.utils.updater import check_for_updates
from gofilecli.utils.windows_integration import (
    install_context_menu,
    is_context_menu_installed,
    uninstall_context_menu,
)


class Settings:
    def __init__(self, db: Database) -> None:
        self.db = db
        self.config = Config()

    def show(self) -> None:
        last_idx = 0
        while True:
            account_status = self.config.get_account_status()
            auto_save = self.config.get_auto_save()
            auto_copy = self.config.get_auto_copy()
            notifications = self.config.get_notifications()
            ctx_installed = is_context_menu_installed()
            history_count = len(self.db.get_history())

            badges = [
                ("Account", account_status, "green" if account_status == "active" else "yellow"),
                ("Auto-Save", "ON" if auto_save else "OFF", "cyan" if auto_save else "red"),
                ("Auto-Copy", "ON" if auto_copy else "OFF", "cyan" if auto_copy else "red"),
            ]
            render_brand_header("Settings", badges=badges)
            console.print(
                Align.center(
                    Panel(
                        f"[dim]Local Data Directory:[/] [white]{get_app_data_dir()}[/]",
                        box=box.ROUNDED,
                        border_style="dim cyan",
                        width=98,
                    )
                )
            )
            console.print()

            options = [
                MenuOption("1", "Account Mode", f"Currently: {account_status}  (Enter to toggle)"),
                MenuOption("2", "Auto-Save History", f"Currently: {'ON' if auto_save else 'OFF'}  (Enter to toggle)"),
                MenuOption("3", "Auto-Copy Link", f"Currently: {'ON' if auto_copy else 'OFF'}  (Enter to toggle)"),
                MenuOption("4", "Desktop Notifications", f"Currently: {'ON' if notifications else 'OFF'}  (Enter to toggle)"),
            ]
            if os.name == "nt":
                options.append(
                    MenuOption(
                        "5",
                        "Windows Right-Click Menu",
                        f"Currently: {'Installed' if ctx_installed else 'Not installed'}  (Enter to toggle)",
                    )
                )
            options.extend([
                MenuOption("6", "Check for Updates", "Query GitHub for latest GoFileCLI release"),
                MenuOption("7", "Clear Upload History", f"{history_count} saved item(s)"),
                MenuOption("8", "Back to Main Menu", "Return to dashboard"),
            ])

            choice = interactive_select(
                options,
                title="Select a setting to toggle or run",
                allow_back=True,
                initial_index=last_idx,
            )

            if choice is None or choice == "8":
                return

            idx_map = {opt.key: i for i, opt in enumerate(options)}
            last_idx = idx_map.get(choice, 0)

            if choice == "1":
                self.config.toggle_account_status()
            elif choice == "2":
                self.config.toggle_auto_save()
            elif choice == "3":
                self.config.toggle_auto_copy()
            elif choice == "4":
                self.config.toggle_notifications()
            elif choice == "5" and os.name == "nt":
                if ctx_installed:
                    uninstall_context_menu()
                else:
                    install_context_menu()
            elif choice == "6":
                with console.status("[bold cyan]Checking GitHub for updates...[/]", spinner="dots"):
                    res = check_for_updates()
                if not res["ok"]:
                    console.print(f"\n  [bold red]Update check failed:[/] {res.get('error')}")
                elif res["update_available"]:
                    console.print(f"\n  [bold green]New version v{res['latest']} available![/] {res['url']}")
                else:
                    console.print(f"\n  [bold cyan]You are up to date (v{res['current']}).[/]")
                pause()
            elif choice == "7":
                if Confirm.ask("\n  [bold red]Clear all upload history permanently?[/]", default=False):
                    self.db.clear_history()
                    console.print("  [bold green]✓ History cleared![/]")
                    sleep(0.9)
