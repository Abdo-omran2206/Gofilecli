"""Interactive GoFile Cloud folder & content manager (active accounts)."""
from __future__ import annotations

import time
from time import sleep

from prompt_toolkit import prompt
from rich import box
from rich.align import Align
from rich.panel import Panel
from rich.prompt import Confirm, Prompt

from gofilecli.lib.config import Config
from gofilecli.lib.gofile import Gofile, GofileError
from gofilecli.utils.ui import (
    MenuOption,
    console,
    copy_link,
    format_size,
    interactive_select,
    pause,
    render_brand_header,
)


class CloudMenu:
    def __init__(self) -> None:
        self.config = Config()

    def show(self) -> None:
        token = self.config.get_token()
        if not (token and self.config.get_account_status() == "active"):
            render_brand_header("Cloud Manager")
            console.print()
            console.print(
                Align.center(
                    Panel(
                        "[bold yellow]Cloud Manager requires an active account with an API token.[/]\n"
                        "[dim]Go to Account → Login to add your GoFile API token.[/]",
                        box=box.ROUNDED,
                        border_style="yellow",
                        width=98,
                    )
                )
            )
            pause()
            return

        with Gofile(token=token) as client:
            while True:
                render_brand_header("Cloud Manager", badges=[("Mode", "Live Cloud", "green")])
                console.print()
                try:
                    with console.status("[bold cyan]Loading your GoFile Cloud root folder...[/]", spinner="dots"):
                        root = client.get_root_contents()
                except GofileError as exc:
                    console.print(Panel(f"[bold red]Failed to load cloud contents:[/] {exc}", border_style="red"))
                    pause()
                    return

                children = root.get("children") or {}
                if not children:
                    console.print(
                        Align.center(Panel("[bold yellow]Your GoFile Cloud root is empty.[/]", border_style="yellow", width=98))
                    )
                    pause()
                    return

                items = list(children.values())
                options = [
                    MenuOption(
                        key="",
                        label=f"{'📁' if it.get('type') == 'folder' else '📄'} {it.get('name', 'unnamed')}",
                        description=f"{it.get('type', '')}  •  {format_size(it.get('size', 0))}"
                        if it.get("type") == "file"
                        else f"folder  •  {it.get('childrenCount', 0)} item(s)",
                        value=it["id"],
                    )
                    for it in items
                ]

                selected_id = interactive_select(
                    options,
                    title="Select a cloud file or folder to manage (Esc/q to go back)",
                    allow_back=True,
                )
                if selected_id is None:
                    return

                selected_item = next((it for it in items if it["id"] == selected_id), None)
                if selected_item:
                    self._manage_item(client, selected_item)

    @staticmethod
    def _manage_item(client: Gofile, item: dict) -> None:
        render_brand_header(f"Cloud Item — {item.get('name', '')}")
        console.print()

        actions = [
            MenuOption("1", "Copy Link", "Copy GoFile download page URL"),
            MenuOption("2", "Set Password", "Protect this item/folder with a password"),
            MenuOption("3", "Set Expiry (Days)", "Auto-expire after N days"),
            MenuOption("4", "Delete from GoFile Cloud", "Permanently remove from GoFile servers"),
            MenuOption("5", "Back", "Return to Cloud Manager"),
        ]
        choice = interactive_select(actions, title="Cloud Actions", allow_back=True)
        if choice is None or choice == "5":
            return

        if choice == "1":
            link = item.get("link") or f"https://gofile.io/d/{item.get('code', '')}"
            copy_link(link)
            console.print(f"\n  [bold green]✓ Copied:[/] {link}")
            sleep(1.0)
        elif choice == "2":
            pwd = prompt("\n  New password: ", is_password=True).strip()
            if pwd:
                try:
                    client.set_folder_option(item["id"], "password", pwd)
                    console.print("  [bold green]✓ Password updated![/]")
                except GofileError as exc:
                    console.print(f"  [bold red]Error:[/] {exc}")
                sleep(1.0)
        elif choice == "3":
            days_str = Prompt.ask("\n  [bold cyan]Expire after how many days?[/]", default="7")
            try:
                days = int(days_str)
                expire_ts = int(time.time()) + days * 86400
                client.set_folder_option(item["id"], "expire", expire_ts)
                console.print(f"  [bold green]✓ Expiry set to {days} day(s)![/]")
            except (ValueError, GofileError) as exc:
                console.print(f"  [bold red]Error:[/] {exc}")
            sleep(1.0)
        elif choice == "4":
            if Confirm.ask(f"\n  [bold red]Permanently delete '{item.get('name')}' from GoFile Cloud?[/]", default=False):
                try:
                    client.delete_contents([item["id"]])
                    console.print("  [bold green]✓ Deleted from GoFile Cloud![/]")
                except GofileError as exc:
                    console.print(f"  [bold red]Error:[/] {exc}")
                sleep(1.0)
