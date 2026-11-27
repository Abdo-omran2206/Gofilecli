"""Argparse parser definition for GoFileCLI."""
from __future__ import annotations

import argparse

from gofilecli.cli.commands import (
    handle_config,
    handle_download,
    handle_history,
    handle_token,
    handle_update,
    handle_upload,
    handle_version,
)


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gofilecli",
        description="GoFileCLI — upload, download & manage files on GoFile.io",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # version
    version_parser = subparsers.add_parser("version", help="Show the version of the application")
    version_parser.set_defaults(func=handle_version)

    # update
    update_parser = subparsers.add_parser("update", help="Check GitHub for a newer release")
    update_parser.set_defaults(func=handle_update)

    # upload
    upload_parser = subparsers.add_parser("upload", help="Upload file(s) or folder(s)")
    upload_parser.add_argument("file_path", nargs="+", metavar="FILE_PATH", help="Path(s) to upload")
    upload_parser.add_argument("--no-save", action="store_true", help="Do not save upload data to history")
    upload_parser.add_argument("--password", metavar="PWD", help="Set folder password (active account)")
    upload_parser.add_argument("--expire", metavar="DAYS", type=int, help="Set expiry in days (active account)")
    upload_parser.add_argument("--qr", action="store_true", help="Render a QR code for the download link")
    upload_parser.set_defaults(func=handle_upload)

    # download
    download_parser = subparsers.add_parser("download", help="Download files from a GoFile link or content ID")
    download_parser.add_argument("url_or_id", metavar="URL_OR_ID", help="GoFile URL or content ID")
    download_parser.add_argument("-o", "--output", default=".", metavar="DIR", help="Destination directory")
    download_parser.add_argument("-p", "--password", metavar="PWD", help="Password if link is protected")
    download_parser.set_defaults(func=handle_download)

    # history
    history_parser = subparsers.add_parser("history", help="View, search, export or manage upload history")
    history_parser.add_argument("--show", metavar="ID", type=int, help="Show details of a history entry by ID")
    history_parser.add_argument("--delete", metavar="ID", type=int, help="Delete a history entry by ID")
    history_parser.add_argument("--clear", action="store_true", help="Clear all upload history")
    history_parser.add_argument("--search", metavar="QUERY", help="Search history by file name or date")
    history_parser.add_argument("--export", metavar="PATH", help="Export history to a .json or .csv file")
    history_parser.set_defaults(func=handle_history)

    # token
    token_parser = subparsers.add_parser("token", help="Manage your GoFile API token")
    token_parser.add_argument("--set", metavar="API_TOKEN", help="Set the API token")
    token_parser.add_argument("--remove", action="store_true", help="Remove the currently set API token")
    token_parser.set_defaults(func=handle_token)

    # config
    config_parser = subparsers.add_parser("config", help="Manage configuration settings")
    config_parser.add_argument("--toggle-autosave", action="store_true", help="Toggle auto-save history")
    config_parser.add_argument("--get-autosave", action="store_true", help="Show auto-save setting")
    config_parser.add_argument("--toggle-autocopy", action="store_true", help="Toggle auto-copy link after upload")
    config_parser.add_argument("--get-autocopy", action="store_true", help="Show auto-copy setting")
    config_parser.add_argument("--toggle-notifications", action="store_true", help="Toggle desktop notifications")
    config_parser.add_argument("--toggle-account-status", action="store_true", help="Toggle account status (active/guest)")
    config_parser.add_argument("--get-account-status", action="store_true", help="Show current account status")
    config_parser.set_defaults(func=handle_config)

    return parser
