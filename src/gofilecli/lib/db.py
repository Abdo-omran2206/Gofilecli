"""SQLite upload history database stored in %LOCALAPPDATA%\\GofileCli\\gofilecli.db."""
from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path
from typing import Any

from gofilecli.utils.paths import get_app_data_dir


class Database:
    """Manages persistent upload history in SQLite."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path: Path = db_path or (get_app_data_dir() / "gofilecli.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.cursor = self.conn.cursor()
        self.init_database()

    def init_database(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_name TEXT NOT NULL,
                orginal_path TEXT NOT NULL,
                gofile_id TEXT NOT NULL,
                download_link TEXT NOT NULL,
                size INTEGER NOT NULL,
                file_type TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self.conn.commit()

    initDataBase = init_database

    def insert_file(
        self,
        file_name: str,
        orginal_path: str,
        gofile_id: str,
        download_link: str,
        size: int,
        file_type: str,
    ) -> None:
        self.cursor.execute(
            """
            INSERT INTO files (file_name, orginal_path, gofile_id, download_link, size, file_type)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (file_name, orginal_path, gofile_id, download_link, size, file_type),
        )
        self.conn.commit()

    def get_folders_id(self) -> list[tuple[Any, ...]]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT gofile_id, file_name FROM files")
        return cursor.fetchall()

    def get_history(self) -> list[tuple[Any, ...]]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, file_name, created_at FROM files ORDER BY id DESC")
        return cursor.fetchall()

    def search_history(self, query: str) -> list[tuple[Any, ...]]:
        like = f"%{query}%"
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id, file_name, created_at FROM files WHERE file_name LIKE ? OR created_at LIKE ? ORDER BY id DESC",
            (like, like),
        )
        return cursor.fetchall()

    def get_all_rows(self) -> list[tuple[Any, ...]]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM files ORDER BY id DESC")
        return cursor.fetchall()

    def get_history_of_file(self, file_id: int | str) -> list[tuple[Any, ...]]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM files WHERE id = ?", (file_id,))
        return cursor.fetchall()

    def delete_file_from_history(self, file_id: int | str) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM files WHERE id = ?", (file_id,))
        self.conn.commit()
        return cursor.rowcount > 0

    def clear_history(self) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM files")
        self.conn.commit()
        return True

    def export_history(self, output_path: str | Path, fmt: str | None = None) -> Path:
        """Export all upload history to JSON or CSV."""
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        resolved_fmt = (fmt or out.suffix.lstrip(".") or "json").lower()
        rows = self.get_all_rows()
        headers = ["id", "file_name", "original_path", "gofile_id", "download_link", "size", "file_type", "created_at"]

        if resolved_fmt == "csv":
            with out.open("w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                writer.writerows(rows)
        else:
            records = [dict(zip(headers, row)) for row in rows]
            out.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
        return out

    def close(self) -> bool:
        try:
            self.conn.close()
            return True
        except Exception:
            return False

    def __enter__(self) -> Database:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
