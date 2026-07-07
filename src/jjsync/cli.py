from pathlib import Path

import click
from rich.console import Console

from jjsync.backend import detect_backend
from jjsync.backend.git_backend import list_ref_tips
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
    tips = list_ref_tips(repo_path, target)
    console = Console()
    render_scan_report(console, target=target, node_id=node_id, backend=backend, tips=tips)


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
