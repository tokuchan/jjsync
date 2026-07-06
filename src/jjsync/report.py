from rich.console import Console
from rich.table import Table

from jjsync.model import RefTip


def render_scan_report(
    console: Console, *, target: str, node_id: str, backend: str, tips: list[RefTip]
) -> None:
    console.print(f"Target: {target}")
    console.print(f"Node:   {node_id}")
    console.print(f"Backend: {backend}")

    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_column()
    table.add_column()
    table.add_column()
    for tip in tips:
        if tip.source == "local":
            label = tip.name
            kind = "local bookmark"
        else:
            label = f"synced/{tip.sender_id}/{tip.target}"
            kind = "drop branch"
        table.add_row(label, tip.commit_id[:7], kind)
    console.print(table)
