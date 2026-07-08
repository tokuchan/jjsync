"""jjsync's Click command surface: `scan` and `sync` (design.md §11, §21)."""

from pathlib import Path

import click
from rich.console import Console

from jjsync.backend import detect_backend, jj_backend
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
from jjsync.config import resolve_node_id
from jjsync.integrate import reduce_to_heads
from jjsync.lock import sync_lock
from jjsync.model import RefTip
from jjsync.publish import PublishDestination, build_publish_plan
from jjsync.report import render_scan_report


@click.group()
def cli() -> None:
    """jjsync: distributed jj/Git synchronization via sender-scoped drop branches."""


@cli.command()
@click.argument("target")
@click.option(
    "--node-id",
    default=None,
    help="This node's id. Falls back to node_id in .jjsync.toml if omitted.",
)
def scan(target: str, node_id: str | None) -> None:
    """Print a read-only status report for `target` (design.md §11.1, §17.1).
    \f

    Args:
        target: The sync target name.
        node_id: This node's id, or `None` to read it from `.jjsync.toml`.

    Raises:
        click.ClickException: If `node_id` is `None` and `.jjsync.toml`
            doesn't provide one either.
    """
    repo_path = Path.cwd()
    try:
        resolved_node_id = resolve_node_id(repo_path, node_id)
    except ValueError as e:
        raise click.ClickException(str(e)) from e
    backend = detect_backend(repo_path)
    tips = scan_tips(repo_path, target)
    console = Console()
    render_scan_report(console, target=target, node_id=resolved_node_id, backend=backend, tips=tips)


@cli.command()
@click.argument("target")
@click.option(
    "--node-id",
    default=None,
    help="This node's id. Falls back to node_id in .jjsync.toml if omitted.",
)
@click.option("--remote", required=True, help="Remote to fetch from and publish to.")
@click.option(
    "--conflict-capable",
    is_flag=True,
    default=False,
    help="Whether --remote can receive unresolved jj conflicts (jj backend only).",
)
def sync(target: str, node_id: str | None, remote: str, conflict_capable: bool) -> None:
    """Fetch, integrate, and publish `target` against `remote` (design.md §11.6, §21).

    Composes: acquire the sync lock -> fetch `remote` -> discover local and
    remote drop-branch tips -> integrate (via the detected backend) ->
    publish, if the result is clean or the destination is conflict-capable.
    \f

    Args:
        target: The sync target name.
        node_id: This node's id, or `None` to read it from `.jjsync.toml`.
        remote: The remote to fetch from and publish to.
        conflict_capable: Whether `remote` may receive unresolved jj
            conflicts (jj backend only; ignored on the git backend, which
            never publishes a conflicted result — design.md §13.2).

    Raises:
        click.ClickException: If `node_id` is `None` and `.jjsync.toml`
            doesn't provide one either, if there's no local `target` and no
            drop tips to sync from, or (git backend) if the merge conflicts.
    """
    repo_path = Path.cwd()
    try:
        resolved_node_id = resolve_node_id(repo_path, node_id)
    except ValueError as e:
        raise click.ClickException(str(e)) from e
    backend = detect_backend(repo_path)
    with sync_lock(repo_path, backend=backend):
        fetch(repo_path, remote)
        local_tips = list_ref_tips(repo_path, target)
        remote_drop_tips = list_remote_drop_tips(repo_path, remote, target)
        local_tip = next((t for t in local_tips if t.source == "local"), None)
        drop_tips = [t for t in local_tips if t.source == "drop"] + remote_drop_tips

        if backend == "jj":
            _sync_jj(repo_path, target, resolved_node_id, remote, local_tip, drop_tips, conflict_capable)
        else:
            _sync_git(repo_path, target, resolved_node_id, remote, local_tip, drop_tips)


def _sync_git(
    repo_path: Path, target: str, node_id: str, remote: str, local_tip: RefTip | None, drop_tips: list[RefTip]
) -> None:
    """The git-backend half of `sync`: merge drop tips into `target`, then publish.

    Args:
        repo_path: The repository's working directory.
        target: The sync target name.
        node_id: This node's id.
        remote: The remote to publish to.
        local_tip: The local target's current tip, if any.
        drop_tips: Local and remote drop-branch tips to merge in.

    Raises:
        click.ClickException: If there's nothing to sync (`local_tip` is
            `None` and `drop_tips` is empty), or the merge conflicts —
            `git_backend.integrate` never publishes a conflicted result
            (design.md §13.2), so a conflict here surfaces as a command
            failure rather than a partial publish.
    """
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
    """The jj-backend half of `sync`: reduce, integrate, then publish if allowed.

    Args:
        repo_path: The repository's working directory.
        target: The sync target name.
        node_id: This node's id.
        remote: The remote to publish to.
        local_tip: The local target's current tip, if any.
        drop_tips: Local and remote drop-branch tips to merge in.
        conflict_capable: Whether `remote` may receive an unresolved
            conflict.

    Raises:
        click.ClickException: If there's nothing to sync (`local_tip` is
            `None` and `drop_tips` is empty).

    A single remaining head after `reduce_to_heads` fast-forwards the
    bookmark instead of creating a redundant merge commit (design.md
    §12.2 steps 6-7). A conflicted result is published only if `remote` is
    marked conflict-capable (design.md §14.2, §21 step 7); otherwise it
    stays local and the command reports it without publishing anything.
    """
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
        ref = jj_backend.publish_conflicted(
            repo_path, remote=remote, node_id=node_id, target=target, commit=commit_id
        )
        click.echo(f"Synced {target} (conflicted, published to conflict-capable peer): {ref}")
    else:
        click.echo("Integration has conflicts; not published (conflict_policy=no-publish)")
        click.echo(f"  Next: resolve conflicts in {target!r} locally")


def main() -> None:
    """Console-script entry point (see `pyproject.toml`'s `[project.scripts]`)."""
    cli()


if __name__ == "__main__":
    main()
