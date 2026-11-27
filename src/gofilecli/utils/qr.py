"""Terminal Unicode half-block QR code renderer."""
from __future__ import annotations

import qrcode
from rich import box
from rich.align import Align
from rich.panel import Panel
from rich.text import Text

from gofilecli.utils.ui import console


def render_qr_code(data: str, title: str = "Scan QR Code") -> None:
    """Render a compact half-block QR code directly in the terminal."""
    qr = qrcode.QRCode(border=1, box_size=1)
    qr.add_data(data)
    qr.make(fit=True)
    matrix = qr.get_matrix()

    lines: list[str] = []
    rows = len(matrix)
    for r in range(0, rows, 2):
        top_row = matrix[r]
        bot_row = matrix[r + 1] if r + 1 < rows else [False] * len(top_row)
        chars: list[str] = []
        for top, bot in zip(top_row, bot_row):
            if top and bot:
                chars.append("█")
            elif top and not bot:
                chars.append("▀")
            elif not top and bot:
                chars.append("▄")
            else:
                chars.append(" ")
        lines.append("".join(chars))

    qr_text = Text("\n".join(lines), style="bold white on black")
    console.print(
        Align.center(
            Panel(
                Align.center(qr_text),
                title=f"[bold cyan]{title}[/]",
                subtitle=f"[dim]{data}[/]",
                box=box.ROUNDED,
                border_style="cyan",
                expand=False,
                padding=(0, 2),
            )
        )
    )
