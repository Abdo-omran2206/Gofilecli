"""GitHub release update checker."""
from __future__ import annotations

import requests

from gofilecli import __version__

_RELEASES_URL = "https://api.github.com/repos/Abdo-omran2206/Gofilecli/releases/latest"


def _parse_version(tag: str) -> tuple[int, ...]:
    cleaned = tag.lstrip("vV").split("-")[0]
    parts: list[int] = []
    for p in cleaned.split("."):
        try:
            parts.append(int(p))
        except ValueError:
            parts.append(0)
    return tuple(parts)


def check_for_updates(timeout: int = 5) -> dict[str, str | bool]:
    """
    Check GitHub for a newer release of GoFileCLI.

    Returns dict with: ok, current, latest, update_available, url, error.
    """
    try:
        resp = requests.get(_RELEASES_URL, timeout=timeout, headers={"Accept": "application/vnd.github+json"})
        if resp.status_code == 404:
            return {
                "ok": True,
                "current": __version__,
                "latest": __version__,
                "update_available": False,
                "url": "https://github.com/Abdo-omran2206/Gofilecli",
            }
        resp.raise_for_status()
        data = resp.json()
        latest_tag = data.get("tag_name", __version__)
        update_avail = _parse_version(latest_tag) > _parse_version(__version__)
        return {
            "ok": True,
            "current": __version__,
            "latest": latest_tag.lstrip("vV"),
            "update_available": update_avail,
            "url": data.get("html_url", "https://github.com/Abdo-omran2206/Gofilecli/releases"),
        }
    except Exception as exc:
        return {
            "ok": False,
            "current": __version__,
            "latest": __version__,
            "update_available": False,
            "error": str(exc),
        }
