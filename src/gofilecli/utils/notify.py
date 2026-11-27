"""Non-blocking desktop toast notifications (Windows)."""
from __future__ import annotations

import os
import subprocess
import threading


def send_notification(title: str, message: str) -> None:
    """Fire-and-forget desktop notification on Windows; no-op elsewhere."""
    if os.name != "nt":
        return

    safe_title = title.replace("'", "''")
    safe_msg = message.replace("'", "''")

    ps_script = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null;"
        "$template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent("
        "[Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
        "$texts = $template.GetElementsByTagName('text');"
        f"$texts.Item(0).AppendChild($template.CreateTextNode('{safe_title}')) > $null;"
        f"$texts.Item(1).AppendChild($template.CreateTextNode('{safe_msg}')) > $null;"
        "$toast = [Windows.UI.Notifications.ToastNotification]::new($template);"
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('GoFileCLI').Show($toast)"
    )

    def _run() -> None:
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=6,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()
