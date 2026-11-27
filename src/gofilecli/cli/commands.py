"""CLI command handlers."""
from __future__ import annotations

import argparse
import time

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from gofilecli import __version__
from gofilecli.lib.config import Config
from gofilecli.lib.db import Database
from gofilecli.lib.gofile import Gofile, GofileError
from gofilecli.screens.history_menu import History
from gofilecli.screens.upload_menu import UploadFile
from gofilecli.utils.notify import send_notification
from gofilecli.utils.qr import render_qr_code
from gofilecli.utils.ui import copy_link, render_brand_header
from gofilecli.utils.updater import check_for_updates

console = Console()


def handle_version(_args: argparse.Namespace) -> None:
    console.print(Panel(Text(f"GoFile CLI version {__version__}", style="bold cyan"), title="Version", border_style="cyan"))


def handle_update(_args: argparse.Namespace) -> None:
    with console.status("[bold cyan]Checking GitHub for updates...[/]", spinner="dots"):
        res = check_for_updates()
    if not res["ok"]:
        console.print(Panel(f"[bold red]Update check failed:[/] {res.get('error')}", border_style="red"))
        return
    if res["update_available"]:
        console.print(
            Panel(
                f"[bold green]New version available:[/] v{res['latest']} (current: v{res['current']})\n"
                f"[cyan]{res['url']}[/]",
                title="Update Available",
                border_style="green",
            )
        )
    else:
        console.print(Panel(f"[bold cyan]You are up to date (v{res['current']}).[/]", title="Up to Date", border_style="cyan"))


def handle_download(args: argparse.Namespace) -> None:
    render_brand_header("Download")
    config = Config()
    with Gofile(token=config.get_token()) as client:
        try:
            downloaded = client.download_content(
                args.url_or_id,
                dest_dir=args.output,
                password=args.password,
            )
        except (GofileError, OSError) as exc:
            console.print(Panel(f"[bold red]Download failed:[/] {exc}", title="Error", border_style="red"))
            return

    lines = "\n".join(f"• {p}" for p in downloaded)
    console.print(Panel(f"[bold green]✓ Downloaded {len(downloaded)} file(s):[/]\n{lines}", title="Download Complete", border_style="green"))
    if config.get_notifications():
        send_notification("GoFileCLI Download Complete", f"Downloaded {len(downloaded)} file(s)")


def handle_history(args: argparse.Namespace) -> None:
    with Database() as db:
        if args.export:
            out = db.export_history(args.export)
            console.print(Panel(f"[bold green]✓ History exported to:[/] {out}", border_style="green"))
            return
        if args.search:
            rows = db.search_history(args.search)
            table = Table(title=f"Search Results for '{args.search}' ({len(rows)})")
            table.add_column("ID", style="cyan", justify="center")
            table.add_column("File Name", style="green")
            table.add_column("Date", style="yellow", justify="center")
            for r in rows:
                table.add_row(str(r[0]), str(r[1]), str(r[2]))
            console.print(table)
            return
        if args.show:
            History(db).view_details(number=args.show)
        if args.delete:
            deleted = db.delete_file_from_history(args.delete)
            console.print(
                f"[bold green]✓ Deleted history entry #{args.delete}[/]"
                if deleted
                else f"[bold yellow]No history entry found with ID #{args.delete}[/]"
            )
        if args.clear:
            db.clear_history()
            console.print("[bold green]✓ Upload history cleared.[/]")
        if not (args.show or args.delete or args.clear):
            History(db).show()


def handle_token(args: argparse.Namespace) -> None:
    config = Config()
    if args.remove:
        config.remove_token()
        console.print(Panel(Text("✓ API token removed successfully.", style="bold green"), title="Success", border_style="green"))
        return
    if args.set:
        try:
            config.add_token(args.set)
            console.print(Panel(Text("✓ API token added successfully.", style="bold green"), title="Success", border_style="green"))
        except ValueError as exc:
            console.print(Panel(Text(str(exc), style="bold red"), title="Error", border_style="red"))
        return

    current_token = config.get_token()
    if current_token:
        console.print(Panel(Text(f"Current API Token: {current_token}", style="bold cyan"), title="API Token", border_style="cyan"))
    else:
        console.print(Panel(Text("No API token is currently set.", style="bold yellow"), title="API Token", border_style="yellow"))


def handle_upload(args: argparse.Namespace) -> None:
    render_brand_header("Upload")
    config = Config()
    with Database() as db:
        upload_screen = UploadFile(db)
        if not upload_screen.api_check():
            return

        for file_path in args.file_path:
            console.print(f"\n[bold magenta]Processing:[/] [white]{file_path}[/]")
            if not file_path.strip():
                console.print(Panel(Text("No file path provided.", style="bold"), title="Warning", border_style="yellow"))
                continue

            path_type = upload_screen.check_path(file_path)
            if path_type is None:
                console.print(Panel(Text(f"Invalid path: {file_path}", style="bold"), title="Error", border_style="red"))
                continue

            try:
                if path_type == "file":
                    data = upload_screen.gofile_client.upload_file(file_path)
                elif path_type == "directory":
                    if not (upload_screen.token and config.get_account_status() == "active"):
                        console.print(Panel("Directory upload requires an active account with a valid API token.", title="Error", border_style="red"))
                        continue
                    data = upload_screen.gofile_client.upload_folder(file_path)
                else:
                    continue
            except (GofileError, OSError) as exc:
                console.print(Panel(Text(f"Upload failed: {exc}", style="bold red"), title="Error", border_style="red"))
                continue

            target = data[0] if isinstance(data, list) and data else data
            folder_id = target.get("parentFolder") if isinstance(target, dict) else None

            if folder_id and upload_screen.token and config.get_account_status() == "active":
                if args.password:
                    try:
                        upload_screen.gofile_client.set_folder_option(folder_id, "password", args.password)
                    except GofileError as exc:
                        console.print(f"[bold yellow]Warning: Could not set password: {exc}[/]")
                if args.expire:
                    try:
                        expire_ts = int(time.time()) + args.expire * 86400
                        upload_screen.gofile_client.set_folder_option(folder_id, "expire", expire_ts)
                    except GofileError as exc:
                        console.print(f"[bold yellow]Warning: Could not set expiry: {exc}[/]")

            saved = False
            if not args.no_save and upload_screen.auto_save:
                saved = upload_screen.save_uploaded_data_core(data, file_path, path_type)

            link = target.get("downloadPage", "") if isinstance(target, dict) else ""
            if link and config.get_auto_copy():
                copy_link(link)

            upload_screen._render_upload_summary(data, path_type, saved, auto_copied=bool(link and config.get_auto_copy()))
            if args.qr and link:
                render_qr_code(link)
            if config.get_notifications() and link:
                send_notification("GoFileCLI Upload Complete", f"{target.get('name', 'File')} uploaded!")


def handle_config(args: argparse.Namespace) -> None:
    config = Config()
    if args.toggle_autosave:
        label = "ON" if config.toggle_auto_save() else "OFF"
        console.print(Panel(Text(f"✓ Auto Save History: {label}", style="bold green"), title="Success", border_style="green"))
    elif args.get_autosave:
        label = "ON" if config.get_auto_save() else "OFF"
        console.print(Panel(Text(f"Auto Save History: {label}", style="bold cyan"), title="Config", border_style="cyan"))
    elif args.toggle_autocopy:
        label = "ON" if config.toggle_auto_copy() else "OFF"
        console.print(Panel(Text(f"✓ Auto Copy Link: {label}", style="bold green"), title="Success", border_style="green"))
    elif args.get_autocopy:
        label = "ON" if config.get_auto_copy() else "OFF"
        console.print(Panel(Text(f"Auto Copy Link: {label}", style="bold cyan"), title="Config", border_style="cyan"))
    elif args.toggle_notifications:
        label = "ON" if config.toggle_notifications() else "OFF"
        console.print(Panel(Text(f"✓ Desktop Notifications: {label}", style="bold green"), title="Success", border_style="green"))
    elif args.toggle_account_status:
        new_status = config.toggle_account_status()
        console.print(Panel(Text(f"✓ Account status: {new_status}", style="bold green"), title="Success", border_style="green"))
    elif args.get_account_status:
        console.print(Panel(Text(f"Current account status: {config.get_account_status()}", style="bold cyan"), title="Config", border_style="cyan"))
    else:
        console.print(Panel(Text("No valid configuration option provided. Use --help for options.", style="bold yellow"), title="Warning", border_style="yellow"))
