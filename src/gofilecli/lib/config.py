"""Application configuration persisted in %LOCALAPPDATA%\\GofileCli\\.env."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv, set_key

from gofilecli.utils.paths import get_app_data_dir


class Config:
    """Manages API token, account status, auto-save, auto-copy, and notifications."""

    def __init__(self, env_path: Path | None = None) -> None:
        self.env_path: Path = env_path or (get_app_data_dir() / ".env")
        self._ensure_env_file()
        self.reload()

    def _ensure_env_file(self) -> None:
        if not self.env_path.exists():
            self.env_path.parent.mkdir(parents=True, exist_ok=True)
            self.env_path.touch()
            set_key(str(self.env_path), "API_TOKEN", "")
            set_key(str(self.env_path), "ACCOUNT_STATUS", "guest")
            set_key(str(self.env_path), "AUTO_SAVE", "true")
            set_key(str(self.env_path), "AUTO_COPY", "true")
            set_key(str(self.env_path), "NOTIFICATIONS", "true")

    def reload(self) -> None:
        load_dotenv(dotenv_path=self.env_path, override=True)

    def get_token(self) -> str | None:
        self.reload()
        token = os.getenv("API_TOKEN", "").strip()
        return token or None

    def get_account_status(self) -> str:
        self.reload()
        return os.getenv("ACCOUNT_STATUS", "guest").strip() or "guest"

    def get_auto_save(self) -> bool:
        self.reload()
        return os.getenv("AUTO_SAVE", "true").strip().lower() == "true"

    def get_auto_copy(self) -> bool:
        self.reload()
        return os.getenv("AUTO_COPY", "true").strip().lower() == "true"

    def get_notifications(self) -> bool:
        self.reload()
        return os.getenv("NOTIFICATIONS", "true").strip().lower() == "true"

    def add_token(self, token: str) -> bool:
        token = token.strip()
        if not token:
            raise ValueError("Token cannot be empty.")
        set_key(str(self.env_path), "API_TOKEN", token)
        set_key(str(self.env_path), "ACCOUNT_STATUS", "active")
        self.reload()
        return True

    def remove_token(self) -> bool:
        set_key(str(self.env_path), "API_TOKEN", "")
        set_key(str(self.env_path), "ACCOUNT_STATUS", "guest")
        self.reload()
        return True

    def toggle_account_status(self) -> str:
        current = self.get_account_status()
        new_status = "guest" if current == "active" else "active"
        set_key(str(self.env_path), "ACCOUNT_STATUS", new_status)
        self.reload()
        return new_status

    def set_account_status(self) -> bool:
        self.toggle_account_status()
        return True

    def toggle_auto_save(self) -> bool:
        new_value = not self.get_auto_save()
        set_key(str(self.env_path), "AUTO_SAVE", "true" if new_value else "false")
        self.reload()
        return new_value

    def toggle_auto_copy(self) -> bool:
        new_value = not self.get_auto_copy()
        set_key(str(self.env_path), "AUTO_COPY", "true" if new_value else "false")
        self.reload()
        return new_value

    def toggle_notifications(self) -> bool:
        new_value = not self.get_notifications()
        set_key(str(self.env_path), "NOTIFICATIONS", "true" if new_value else "false")
        self.reload()
        return new_value
