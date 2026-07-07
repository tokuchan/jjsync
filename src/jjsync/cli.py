from pathlib import Path

import click
from rich.console import Console

from jjsync.backend import detect_backend
from jjsync.backend.git_backend import fetch, integrate, list_ref_tips, list_remote_drop_tips, publish, scan_tips
from jjsync.lock import sync_lock
from jjsync.report import render_scan_report


@click.group()
def cli() -> None:
    pass


@cli.command()
@click.argument("target")
@click.option("--node-id", required=True, help="This node's id.")
def scan(target: str, node_id: str) -> None:
    repo_path = Path.cwd()
    backend = detect_backend(repo_path)
    tips = scan_tips(repo_path, target)
    console = Console()
    render_scan_report(console, target=target, node_id=node_id, backend=backend, tips=tips)


@cli.command()
@click.argument("target")
@click.option("--node-id", required=True, help="This node's id.")
@click.option("--remote", required=True, help="Remote to fetch from and publish to.")
def sync(target: str, node_id: str, remote: str) -> None:
    repo_path = Path.cwd()
    backend = detect_backend(repo_path)
    with sync_lock(repo_path, backend=backend):
        fetch(repo_path, remote)
        local_tips = list_ref_tips(repo_path, target)
        remote_drop_tips = list_remote_drop_tips(repo_path, remote, target)
        local_tip = next((t for t in local_tips if t.source == "local"), None)
        candidate_refs = [t.name for t in local_tips if t.source == "drop"] + [
            t.name for t in remote_drop_tips
        ]
        if candidate_refs:
            merged_commit = integrate(repo_path, target, candidate_refs)
        elif local_tip is not None:
            merged_commit = local_tip.commit_id
        else:
            raise click.ClickException(f"no local {target!r} to sync")
        result = publish(repo_path, remote=remote, node_id=node_id, target=target, commit=merged_commit)
        click.echo(f"Synced {target}: {result.drop_ref}")
        if result.direct_push_rejected:
            click.echo(f"  direct push of {target!r} was rejected (drop branch still published)")


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
