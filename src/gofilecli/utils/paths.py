"""Centralised application-data directory resolution."""
from __future__ import annotations

import os
from pathlib import Path

_APP_NAME = "GofileCli"


def get_app_data_dir() -> Path:
    """
    Return (and create if needed) the platform-appropriate data directory.

    Windows  → %LOCALAPPDATA%\\GofileCli
    Others   → ~/.local/share/GofileCli
    """
    local_app_data = os.environ.get("LOCALAPPDATA")
    base = Path(local_app_data) if local_app_data else Path.home() / ".local" / "share"
    app_dir = base / _APP_NAME
    app_dir.mkdir(parents=True, exist_ok=True)
    return app_dir
