import argparse
from cli.commands import handle_history, handle_token, handle_upload , handle_version , handle_config

def create_parser():
    parser = argparse.ArgumentParser(description="GoFile CLI Application")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    version_parser = subparsers.add_parser("version", help="Show the version of the application")
    version_parser.set_defaults(func=handle_version)  # No action needed, version is handled by argparse

    upload_parser = subparsers.add_parser("upload", help="Upload a file directly from the command line")
    upload_parser.add_argument("file_path", nargs="+", metavar="FILE_PATH", help="Path to the file(s) or folder(s) to upload")
    upload_parser.add_argument("--no-save", action="store_true", help="Do not save upload data to the database")
    upload_parser.set_defaults(func=handle_upload)  # You would need to implement handle_upload in commands.py

    history_parser = subparsers.add_parser("history", help="View upload history directly from the command line")
    history_parser.add_argument("history", nargs="?", help="View upload history directly from the command line")
    history_parser.add_argument("--show", metavar="ID", type=int, help="Show details of a history entry by ID")
    history_parser.add_argument("--delete", metavar="ID", type=int, help="Delete a history entry by ID")
    history_parser.add_argument("--clear", action="store_true", help="Clear all upload history")
    history_parser.set_defaults(func=handle_history)

    token_parser = subparsers.add_parser("token", help="Set API token directly from the command line")
    token_parser.add_argument("--set", metavar="API_TOKEN", help="The API token to set")
    token_parser.add_argument("--remove", metavar="REMOVE_API_TOKEN", help="Remove the currently set API token")
    token_parser.set_defaults(func=handle_token)

    config_parser = subparsers.add_parser("config", help="Manage configuration settings directly from the command line")
    config_parser.add_argument("--toggle-autosave", action="store_true", help="Toggle auto save history setting (on/off)")
    config_parser.add_argument("--get-autosave", action="store_true", help="Get current auto save history setting")
    config_parser.add_argument("--toggle-account-status", action="store_true", help="Toggle account status between active and guest")
    config_parser.add_argument("--get-account-status", action="store_true", help="Get current account status")
    config_parser.set_defaults(func=handle_config)
    return parser