from pathlib import Path

import click
from rich.console import Console

from jjsync.backend import detect_backend
from jjsync.backend.git_backend import (
    GitMergeConflict,
    fetch,
    is_ancestor,
    list_ref_tips,
    list_remote_drop_tips,
    publish,
    scan_tips,
)
from jjsync.backend.git_backend import integrate as git_integrate
from jjsync.backend import jj_backend
from jjsync.integrate import reduce_to_heads
from jjsync.lock import sync_lock
from jjsync.model import RefTip
from jjsync.publish import PublishDestination, build_publish_plan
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
@click.option(
    "--conflict-capable",
    is_flag=True,
    default=False,
    help="Whether --remote can receive unresolved jj conflicts (jj backend only).",
)
def sync(target: str, node_id: str, remote: str, conflict_capable: bool) -> None:
    repo_path = Path.cwd()
    backend = detect_backend(repo_path)
    with sync_lock(repo_path, backend=backend):
        fetch(repo_path, remote)
        local_tips = list_ref_tips(repo_path, target)
        remote_drop_tips = list_remote_drop_tips(repo_path, remote, target)
        local_tip = next((t for t in local_tips if t.source == "local"), None)
        drop_tips = [t for t in local_tips if t.source == "drop"] + remote_drop_tips

        if backend == "jj":
            _sync_jj(repo_path, target, node_id, remote, local_tip, drop_tips, conflict_capable)
        else:
            _sync_git(repo_path, target, node_id, remote, local_tip, drop_tips)


def _sync_git(
    repo_path: Path, target: str, node_id: str, remote: str, local_tip: RefTip | None, drop_tips: list[RefTip]
) -> None:
    if drop_tips:
        try:
            merged_commit = git_integrate(repo_path, target, [t.name for t in drop_tips])
        except GitMergeConflict as e:
            raise click.ClickException(str(e)) from e
    elif local_tip is not None:
        merged_commit = local_tip.commit_id
    else:
        raise click.ClickException(f"no local {target!r} to sync")
    result = publish(repo_path, remote=remote, node_id=node_id, target=target, commit=merged_commit)
    click.echo(f"Synced {target}: {result.drop_ref}")
    if result.direct_push_rejected:
        click.echo(f"  direct push of {target!r} was rejected (drop branch still published)")


def _sync_jj(
    repo_path: Path,
    target: str,
    node_id: str,
    remote: str,
    local_tip: RefTip | None,
    drop_tips: list[RefTip],
    conflict_capable: bool,
) -> None:
    # design.md §12.2 step 6-7: candidates are the local target plus every
    # drop tip, reduced to a minimal antichain of heads before integrating.
    candidate_ids = list(
        dict.fromkeys(([local_tip.commit_id] if local_tip else []) + [t.commit_id for t in drop_tips])
    )
    if not candidate_ids:
        raise click.ClickException(f"no local {target!r} to sync")

    heads = reduce_to_heads(candidate_ids, is_ancestor=lambda a, b: is_ancestor(repo_path, a, b))

    if len(heads) == 1:
        commit_id, conflicted = heads[0], False
        if local_tip is None or commit_id != local_tip.commit_id:
            jj_backend.fast_forward(repo_path, target, commit_id)
    else:
        commit_id, conflicted = jj_backend.integrate(repo_path, target, heads)

    if not conflicted:
        result = publish(repo_path, remote=remote, node_id=node_id, target=target, commit=commit_id)
        click.echo(f"Synced {target}: {result.drop_ref}")
        return

    # design.md §21 step 7 / §14.2: a conflicted integration stays local
    # unless the destination is a conflict-capable jj node.
    dest = PublishDestination(
        remote=remote,
        node_id=remote,
        node_kind="jj" if conflict_capable else "unknown",
        conflict_capable=conflict_capable,
    )
    plan = build_publish_plan([dest], conflicted=True)
    if remote in plan.conflict_drop_refs:
        ref = jj_backend.publish_conflicted(repo_path, remote=remote, node_id=node_id, target=target, commit=commit_id)
        click.echo(f"Synced {target} (conflicted, published to conflict-capable peer): {ref}")
    else:
        click.echo(f"Integration has conflicts; not published (conflict_policy=no-publish)")
        click.echo(f"  Next: resolve conflicts in {target!r} locally")


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
