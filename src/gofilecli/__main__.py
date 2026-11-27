"""Application entry point — launches CLI subcommands or interactive TUI."""
from __future__ import annotations

from gofilecli.cli.parser import create_parser
from gofilecli.lib.config import Config
from gofilecli.lib.db import Database
from gofilecli.screens.account_menu import AccountMenu
from gofilecli.screens.cloud_menu import CloudMenu
from gofilecli.screens.download_menu import DownloadMenu
from gofilecli.screens.history_menu import History
from gofilecli.screens.settings_menu import Settings
from gofilecli.screens.upload_menu import UploadFile
from gofilecli.utils.ui import MenuOption, console, interactive_select, render_brand_header


def render_main_menu(config: Config, db: Database) -> None:
    status = config.get_account_status()
    autosave = config.get_auto_save()
    history_count = len(db.get_history())

    badges = [
        ("Account", "● Active" if status == "active" else "○ Guest", "green" if status == "active" else "yellow"),
        ("Auto-Save", "ON" if autosave else "OFF", "cyan" if autosave else "red"),
        ("Uploads", str(history_count), "white"),
    ]
    render_brand_header("Main Menu", badges=badges)
    console.print()


def run_tui() -> None:
    config = Config()
    with Database() as db:
        try:
            last_idx = 0
            while True:
                render_main_menu(config, db)
                options = [
                    MenuOption("1", "Upload File / Folder", "Send files or folders with live progress"),
                    MenuOption("2", "Download from Link", "Download files from any GoFile URL or ID"),
                    MenuOption("3", "Upload History", "Search, QR code, export & manage uploads"),
                    MenuOption("4", "Cloud Manager", "Browse & manage your GoFile Cloud folders"),
                    MenuOption("5", "Account", "API token login, logout & live info"),
                    MenuOption("6", "Settings", "Auto-save, auto-copy, notifications & updates"),
                    MenuOption("7", "Exit", "Close GoFileCLI"),
                ]
                choice = interactive_select(
                    options,
                    title="What would you like to do?",
                    allow_back=True,
                    initial_index=last_idx,
                )

                if choice is None or choice == "7":
                    console.print("\n[bold cyan]Goodbye![/]")
                    break

                last_idx = int(choice) - 1
                if choice == "1":
                    UploadFile(db).show()
                elif choice == "2":
                    DownloadMenu().show()
                elif choice == "3":
                    History(db).show()
                elif choice == "4":
                    CloudMenu().show()
                elif choice == "5":
                    AccountMenu(db).show()
                elif choice == "6":
                    Settings(db).show()
        except KeyboardInterrupt:
            console.print("\n[bold red]Interrupted by user. Exiting...[/]")


def main() -> None:
    parser = create_parser()
    args = parser.parse_args()
    if hasattr(args, "func"):
        args.func(args)
    else:
        run_tui()


if __name__ == "__main__":
    main()
