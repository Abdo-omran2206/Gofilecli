"""Upscaled GoFile.io REST API client: parallel uploads, downloads with resume, & cloud management."""
from __future__ import annotations

import hashlib
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
)
from urllib3.util.retry import Retry

from gofilecli.utils.ui import console, upload_progress_bar


class GofileError(Exception):
    """Base exception for GoFile API and client errors."""


class GofileAPIError(GofileError):
    """Raised when the GoFile API returns a non-ok status or HTTP error."""

    def __init__(self, message: str, status_code: int | None = None, payload: Any = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


class Gofile:
    """Modern HTTP client for the GoFile.io API with session pooling, retries, downloads & parallel uploads."""

    API_BASE = "https://api.gofile.io"
    DEFAULT_TIMEOUT = (10, 120)
    _PUBLIC_WT = "4fd6sg89d7s6"

    def __init__(self, token: str | None = None, timeout: tuple[int, int] | int = DEFAULT_TIMEOUT) -> None:
        self.token = token.strip() if token else None
        self.timeout = timeout
        self._session = self._build_session()

    @staticmethod
    def _build_session() -> requests.Session:
        session = requests.Session()
        retry = Retry(
            total=3,
            backoff_factor=0.6,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET", "POST", "PUT", "DELETE"),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry, pool_connections=10, pool_maxsize=10)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        session.headers.update({"User-Agent": "GoFileCLI/2.1"})
        return session

    def _auth_headers(self) -> dict[str, str]:
        if self.token:
            return {"Authorization": f"Bearer {self.token}"}
        return {}

    def _parse_response(self, response: requests.Response) -> dict[str, Any]:
        try:
            body = response.json()
        except ValueError as exc:
            raise GofileAPIError(
                f"Invalid JSON response (HTTP {response.status_code})",
                status_code=response.status_code,
            ) from exc

        if not response.ok or body.get("status") != "ok":
            err_msg = body.get("status") or f"HTTP {response.status_code}"
            raise GofileAPIError(
                f"GoFile API error: {err_msg}",
                status_code=response.status_code,
                payload=body,
            )
        return body.get("data", {})

    @staticmethod
    def extract_content_id(url_or_id: str) -> str:
        """Extract content ID from a GoFile URL (https://gofile.io/d/xxxx) or return raw ID."""
        cleaned = url_or_id.strip().rstrip("/")
        match = re.search(r"gofile\.io/d/([A-Za-z0-9_-]+)", cleaned)
        if match:
            return match.group(1)
        return cleaned.split("/")[-1]

    def check_api(self) -> bool:
        try:
            resp = self._session.get(f"{self.API_BASE}/servers", timeout=10)
            data = resp.json()
            return resp.ok and data.get("status") == "ok"
        except Exception:
            return False

    checkApi = check_api

    def get_best_server(self) -> str:
        resp = self._session.get(f"{self.API_BASE}/servers", timeout=10)
        data = self._parse_response(resp)
        servers = data.get("servers") or []
        if not servers:
            raise GofileAPIError("No available GoFile upload servers returned.")
        return servers[0]["name"]

    def get_account_id(self) -> str:
        if not self.token:
            raise GofileError("API token is required to fetch account details.")
        resp = self._session.get(f"{self.API_BASE}/accounts/getid", headers=self._auth_headers(), timeout=10)
        return self._parse_response(resp)["id"]

    def get_account_info(self) -> dict[str, Any]:
        account_id = self.get_account_id()
        resp = self._session.get(f"{self.API_BASE}/accounts/{account_id}", headers=self._auth_headers(), timeout=10)
        return self._parse_response(resp)

    def create_folder(self, parent_folder_id: str, folder_name: str) -> dict[str, Any]:
        if not self.token:
            raise GofileError("API token is required to create a folder.")
        resp = self._session.post(
            f"{self.API_BASE}/contents/createFolder",
            headers=self._auth_headers(),
            json={"parentFolderId": parent_folder_id, "folderName": folder_name},
            timeout=15,
        )
        return self._parse_response(resp)

    def set_folder_option(self, content_id: str, option: str, value: Any) -> dict[str, Any]:
        """Update folder option ('password', 'expire', 'description', 'public')."""
        if not self.token:
            raise GofileError("API token is required to update folder options.")
        resp = self._session.put(
            f"{self.API_BASE}/contents/{content_id}/update",
            headers=self._auth_headers(),
            json={"attribute": option, "attributeValue": value},
            timeout=15,
        )
        return self._parse_response(resp)

    def delete_contents(self, content_ids: list[str]) -> dict[str, Any]:
        """Delete one or more files/folders from GoFile Cloud."""
        if not self.token:
            raise GofileError("API token is required to delete cloud content.")
        resp = self._session.delete(
            f"{self.API_BASE}/contents",
            headers=self._auth_headers(),
            json={"contentsId": ",".join(content_ids)},
            timeout=15,
        )
        return self._parse_response(resp)

    def get_content_info(self, url_or_id: str, password: str | None = None) -> dict[str, Any]:
        """Fetch metadata & child files for a GoFile folder/link."""
        content_id = self.extract_content_id(url_or_id)
        params: dict[str, str] = {"wt": self._PUBLIC_WT}
        if password:
            params["password"] = hashlib.sha256(password.encode("utf-8")).hexdigest()
        resp = self._session.get(
            f"{self.API_BASE}/contents/{content_id}",
            headers=self._auth_headers(),
            params=params,
            timeout=15,
        )
        return self._parse_response(resp)

    def get_root_contents(self) -> dict[str, Any]:
        """Fetch the root folder contents for the authenticated account."""
        info = self.get_account_info()
        root_id = info.get("rootFolder")
        if not root_id:
            raise GofileAPIError("Account info did not include a rootFolder ID.")
        return self.get_content_info(root_id)

    def download_file(
        self,
        download_url: str,
        dest_path: str | Path,
        show_progress: bool = True,
    ) -> Path:
        """Download a single file URL to `dest_path` with `.part` resume support."""
        target = Path(dest_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        part_file = target.with_name(target.name + ".part")

        existing_bytes = part_file.stat().st_size if part_file.exists() else 0
        headers = dict(self._auth_headers())
        if existing_bytes > 0:
            headers["Range"] = f"bytes={existing_bytes}-"

        with self._session.get(download_url, headers=headers, stream=True, timeout=self.timeout) as resp:
            if resp.status_code == 416:
                part_file.replace(target)
                return target
            resp.raise_for_status()

            is_resumed = resp.status_code == 206 and existing_bytes > 0
            mode = "ab" if is_resumed else "wb"
            if not is_resumed:
                existing_bytes = 0

            content_length = int(resp.headers.get("content-length", 0))
            total_size = existing_bytes + content_length if content_length else 0

            if show_progress:
                with Progress(
                    SpinnerColumn(),
                    TextColumn("[bold green]Downloading[/] [white]{task.fields[file_name]}[/]"),
                    BarColumn(bar_width=None, complete_style="green", finished_style="bright_green"),
                    "[progress.percentage]{task.percentage:>3.0f}%",
                    "•",
                    DownloadColumn(),
                    "•",
                    TransferSpeedColumn(),
                    "•",
                    TimeRemainingColumn(),
                    console=console,
                ) as progress:
                    task = progress.add_task(
                        "download",
                        total=total_size or None,
                        completed=existing_bytes,
                        file_name=target.name,
                    )
                    with part_file.open(mode) as f:
                        for chunk in resp.iter_content(chunk_size=65536):
                            if chunk:
                                f.write(chunk)
                                progress.update(task, advance=len(chunk))
            else:
                with part_file.open(mode) as f:
                    for chunk in resp.iter_content(chunk_size=65536):
                        if chunk:
                            f.write(chunk)

        part_file.replace(target)
        return target

    def download_content(
        self,
        url_or_id: str,
        dest_dir: str | Path = ".",
        password: str | None = None,
        show_progress: bool = True,
    ) -> list[Path]:
        """Download all files from a GoFile link/content ID into `dest_dir`."""
        data = self.get_content_info(url_or_id, password=password)
        if data.get("passwordStatus") == "passwordRequired":
            raise GofileError("This GoFile link is password-protected.")
        if data.get("passwordStatus") == "passwordWrong":
            raise GofileError("Incorrect password for this GoFile link.")

        out_dir = Path(dest_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        children = data.get("children") or {}
        if not children and data.get("link"):
            return [self.download_file(data["link"], out_dir / data["name"], show_progress=show_progress)]

        downloaded: list[Path] = []
        for item in children.values():
            if item.get("type") == "file" and item.get("link"):
                downloaded.append(
                    self.download_file(item["link"], out_dir / item["name"], show_progress=show_progress)
                )
        if not downloaded:
            raise GofileError("No downloadable files found at that GoFile link.")
        return downloaded

    def upload_file(
        self,
        file_path: str | Path,
        folder_id: str | None = None,
        show_progress: bool = True,
    ) -> dict[str, Any]:
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"File not found: {path}")

        server = self.get_best_server()
        url = f"https://{server}.gofile.io/contents/uploadfile"

        payload: dict[str, str] = {}
        if folder_id:
            payload["folderId"] = folder_id

        headers = self._auth_headers()
        file_name = path.name
        total_size = path.stat().st_size

        with path.open("rb") as f:
            if show_progress:
                with upload_progress_bar(f, file_name, total_size) as progress_file:
                    files = {"file": (file_name, progress_file, "application/octet-stream")}
                    resp = self._session.post(
                        url, data=payload, files=files, headers=headers, timeout=self.timeout
                    )
            else:
                files = {"file": (file_name, f, "application/octet-stream")}
                resp = self._session.post(
                    url, data=payload, files=files, headers=headers, timeout=self.timeout
                )

        return self._parse_response(resp)

    def upload_folder(
        self,
        folder_path: str | Path,
        show_progress: bool = True,
        max_workers: int = 3,
    ) -> list[dict[str, Any]]:
        """Upload all files in `folder_path` into a GoFile folder concurrently."""
        root_dir = Path(folder_path)
        if not root_dir.is_dir():
            raise NotADirectoryError(f"Directory not found: {root_dir}")

        files = sorted(p for p in root_dir.rglob("*") if p.is_file())
        if not files:
            raise GofileError(f"No files found inside directory: {root_dir}")

        results: list[dict[str, Any]] = []
        first_upload = self.upload_file(files[0], show_progress=show_progress)
        results.append(first_upload)

        if len(files) == 1:
            return results

        folder_id = first_upload.get("parentFolder")
        if not folder_id:
            raise GofileAPIError("GoFile did not return a parentFolder ID for the first upload.")

        remaining = files[1:]
        with ThreadPoolExecutor(max_workers=max(1, max_workers)) as pool:
            futures = {
                pool.submit(self.upload_file, file, folder_id, False): file
                for file in remaining
            }
            if show_progress:
                with Progress(
                    SpinnerColumn(),
                    TextColumn("[bold cyan]Uploading folder[/] ({task.completed}/{task.total} remaining files)"),
                    BarColumn(bar_width=None, complete_style="bright_cyan", finished_style="green"),
                    "[progress.percentage]{task.percentage:>3.0f}%",
                    console=console,
                ) as progress:
                    task = progress.add_task("folder", total=len(remaining))
                    for fut in as_completed(futures):
                        results.append(fut.result())
                        progress.advance(task, 1)
            else:
                for fut in as_completed(futures):
                    results.append(fut.result())

        return results

    def close(self) -> None:
        self._session.close()

    def __enter__(self) -> Gofile:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
