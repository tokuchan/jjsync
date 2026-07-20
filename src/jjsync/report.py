"""Rich rendering of a scan report (design.md §17.1)."""

from rich.console import Console
from rich.table import Table
from rich.tree import Tree

from jjsync.config import NodeInfo
from jjsync.doctor import DoctorCheck
from jjsync.model import RefTip


def render_scan_report(
    console: Console, *, target: str, node_id: str, backend: str, tips: list[RefTip]
) -> None:
    """Print a scan report: target/node/backend header, ref tips, remote status.

    Args:
        console: The Rich console to print to.
        target: The sync target name.
        node_id: This node's id.
        backend: The detected backend (``"jj"`` or ``"git"``), for display
            only.
        tips: The ref tips to render — typically the output of
            `jjsync.backend.git_backend.scan_tips`. Local and drop tips
            render in one table; remote-target tips (if any) render in a
            second "Remote targets:" section showing each one's
            `RefTip.relationship` to the local tip.
    """
    console.print(f"Target: {target}")
    console.print(f"Node:   {node_id}")
    console.print(f"Backend: {backend}")

    local_and_drop = [tip for tip in tips if tip.source in ("local", "drop")]
    remote_tips = [tip for tip in tips if tip.source == "remote-target"]

    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_column()
    table.add_column()
    table.add_column()
    for tip in local_and_drop:
        if tip.source == "local":
            label = tip.name
            kind = "local bookmark"
        else:
            label = f"synced/{tip.sender_id}/{tip.target}"
            kind = "drop branch"
        table.add_row(label, tip.commit_id[:7], kind)
    console.print(table)

    if remote_tips:
        console.print("Remote targets:")
        remote_table = Table(show_header=False, box=None, padding=(0, 1))
        remote_table.add_column()
        remote_table.add_column()
        remote_table.add_column()
        for tip in remote_tips:
            label = f"{tip.target}@{tip.remote}"
            status = "same as local" if tip.relationship == "same" else tip.relationship
            remote_table.add_row(label, tip.commit_id[:7], status)
        console.print(remote_table)


def render_node_list_report(console: Console, *, nodes: dict[str, NodeInfo]) -> None:
    """Print a table of the ``.jjsync.toml`` node registry (design.md §8.1).

    Args:
        console: The Rich console to print to.
        nodes: The parsed node registry, as returned by
            `jjsync.config.parse_node_registry` — id order is preserved.
    """
    table = Table(show_header=True, box=None, padding=(0, 1))
    table.add_column("node")
    table.add_column("kind")
    table.add_column("conflict-capable")
    table.add_column("trusted")
    for node_id, info in nodes.items():
        table.add_row(node_id, info.kind, str(info.conflict_capable), str(info.trusted))
    console.print(table)


def render_graph_report(console: Console, *, target: str, tips: list[RefTip]) -> None:
    """Print `target`'s tips as a Rich `Tree` (design.md §11 `jjsync graph`).

    Args:
        console: The Rich console to print to.
        target: The sync target name, rendered as the tree's root.
        tips: The ref tips to render — typically the output of
            `jjsync.backend.git_backend.scan_tips`. Same data `scan`
            renders as a table; this is a tree view of it, not a
            different data source.
    """
    tree = Tree(target)
    for tip in tips:
        if tip.source == "local":
            tree.add(f"{tip.name} ({tip.commit_id[:7]}) [local bookmark]")
        elif tip.source == "drop":
            tree.add(f"synced/{tip.sender_id}/{tip.target} ({tip.commit_id[:7]}) [drop branch]")
        else:
            status = "same as local" if tip.relationship == "same" else tip.relationship
            tree.add(f"{tip.target}@{tip.remote} ({tip.commit_id[:7]}) [{status}]")
    console.print(tree)


_STATUS_LABEL = {"ok": "OK", "warn": "WARN", "fail": "FAIL"}


def render_doctor_report(console: Console, *, checks: list[DoctorCheck]) -> None:
    """Print a table of `jjsync doctor` check results.

    Args:
        console: The Rich console to print to.
        checks: The checks to render, as returned by
            `jjsync.doctor.run_doctor_checks` — rendered in the given
            order.
    """
    table = Table(show_header=True, box=None, padding=(0, 1))
    table.add_column("check")
    table.add_column("status")
    table.add_column("detail")
    for check in checks:
        table.add_row(check.name, _STATUS_LABEL[check.status], check.detail)
    console.print(table)
