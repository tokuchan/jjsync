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
    list_remote_target_tips,
    publish,
    scan_tips,
)
from jjsync.backend.git_backend import integrate as git_integrate
from jjsync.config import parse_node_registry, resolve_node_id, resolve_remotes
from jjsync.integrate import reduce_to_heads
from jjsync.lock import sync_lock
from jjsync.model import RefTip
from jjsync.publish import PublishDestination, build_publish_plan
from jjsync.report import render_node_list_report, render_scan_report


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


@cli.command(name="fetch")
@click.argument("target")
@click.option(
    "--remote",
    default=None,
    help="Remote to fetch. Falls back to [targets.<target>].remotes in .jjsync.toml if omitted.",
)
def fetch_cmd(target: str, remote: str | None) -> None:
    """Fetch `target`'s configured remotes, without integrating or publishing (design.md §11.2).
    \f

    Args:
        target: The sync target name.
        remote: A single remote to fetch, or `None` to use every remote
            listed in `.jjsync.toml`'s ``[targets.<target>]`` table.

    Raises:
        click.ClickException: If `remote` is `None` and `.jjsync.toml` has
            no usable `[targets.<target>].remotes`.
    """
    repo_path = Path.cwd()
    try:
        remotes = resolve_remotes(repo_path, target, remote)
    except ValueError as e:
        raise click.ClickException(str(e)) from e
    for r in remotes:
        fetch(repo_path, r)
        click.echo(f"Fetched {r}")


@cli.command()
@click.argument("target")
@click.option(
    "--node-id",
    default=None,
    help="This node's id. Falls back to node_id in .jjsync.toml if omitted.",
)
@click.option(
    "--remote",
    default=None,
    help="Remote to fetch from and publish to. Falls back to [targets.<target>].remotes "
    "in .jjsync.toml if omitted (design.md §12.2 step 4: syncs against every configured "
    "remote, not just one).",
)
@click.option(
    "--conflict-capable",
    is_flag=True,
    default=False,
    help="Whether the remote(s) can receive unresolved jj conflicts (jj backend only).",
)
def sync(target: str, node_id: str | None, remote: str | None, conflict_capable: bool) -> None:
    """Fetch, integrate, and publish `target` against its remotes (design.md §11.6, §12.2, §21).

    Composes: acquire the sync lock -> fetch every resolved remote ->
    discover local and (unioned across remotes) remote drop-branch tips ->
    integrate once (via the detected backend) -> publish to every resolved
    remote, if the result is clean or the destination is conflict-capable.
    \f

    Args:
        target: The sync target name.
        node_id: This node's id, or `None` to read it from `.jjsync.toml`.
        remote: A single remote to fetch from and publish to, or `None` to
            use every remote listed in `.jjsync.toml`'s
            ``[targets.<target>]`` table.
        conflict_capable: Whether the resolved remote(s) may receive
            unresolved jj conflicts (jj backend only; ignored on the git
            backend, which never publishes a conflicted result — design.md
            §13.2).

    Raises:
        click.ClickException: If `node_id` is `None` and `.jjsync.toml`
            doesn't provide one either, if `remote` is `None` and
            `.jjsync.toml` has no usable `[targets.<target>].remotes`, if
            there's no local `target` and no drop tips to sync from, or
            (git backend) if the merge conflicts.
    """
    repo_path = Path.cwd()
    try:
        resolved_node_id = resolve_node_id(repo_path, node_id)
        remotes = resolve_remotes(repo_path, target, remote)
    except ValueError as e:
        raise click.ClickException(str(e)) from e
    backend = detect_backend(repo_path)
    with sync_lock(repo_path, backend=backend):
        for r in remotes:
            fetch(repo_path, r)
        local_tips = list_ref_tips(repo_path, target)
        remote_drop_tips = [t for r in remotes for t in list_remote_drop_tips(repo_path, r, target)]
        # design.md §12.2 step 6 / §13.1 step 6: a peer's direct target
        # bookmark is its own candidate source, distinct from drop tips --
        # scoped to `remotes` (this target's configured remotes), not every
        # remote the repo happens to have fetched for unrelated purposes.
        remote_target_tips = [t for t in list_remote_target_tips(repo_path, target) if t.remote in remotes]
        local_tip = next((t for t in local_tips if t.source == "local"), None)
        drop_tips = [t for t in local_tips if t.source == "drop"] + remote_drop_tips

        if backend == "jj":
            _sync_jj(
                repo_path,
                target,
                resolved_node_id,
                remotes,
                local_tip,
                drop_tips,
                remote_target_tips,
                conflict_capable,
            )
        else:
            _sync_git(repo_path, target, resolved_node_id, remotes, local_tip, drop_tips, remote_target_tips)


def _sync_git(
    repo_path: Path,
    target: str,
    node_id: str,
    remotes: list[str],
    local_tip: RefTip | None,
    drop_tips: list[RefTip],
    remote_target_tips: list[RefTip],
) -> None:
    """The git-backend half of `sync`: merge candidates into `target`, then publish to every remote.

    Args:
        repo_path: The repository's working directory.
        target: The sync target name.
        node_id: This node's id.
        remotes: The remotes to publish to (design.md §12.4: the drop
            bookmark is published to every configured remote, not just
            one).
        local_tip: The local target's current tip, if any.
        drop_tips: Local and remote drop-branch tips to merge in.
        remote_target_tips: Remote peers' direct target-bookmark tips to
            merge in (design.md §13.1 step 6) — distinct from `drop_tips`,
            since a peer may have advanced `target` directly without ever
            publishing a drop branch.

    Raises:
        click.ClickException: If there's nothing to sync (`local_tip` is
            `None` and both `drop_tips` and `remote_target_tips` are
            empty), or the merge conflicts — `git_backend.integrate` never
            publishes a conflicted result (design.md §13.2), so a conflict
            here surfaces as a command failure rather than a partial
            publish.
    """
    candidates = drop_tips + remote_target_tips
    if candidates:
        try:
            merged_commit = git_integrate(repo_path, target, [t.name for t in candidates])
        except GitMergeConflict as e:
            raise click.ClickException(str(e)) from e
    elif local_tip is not None:
        merged_commit = local_tip.commit_id
    else:
        raise click.ClickException(f"no local {target!r} to sync")
    for remote in remotes:
        result = publish(repo_path, remote=remote, node_id=node_id, target=target, commit=merged_commit)
        click.echo(f"Synced {target} to {remote}: {result.drop_ref}")
        if result.direct_push_rejected:
            click.echo(f"  direct push of {target!r} to {remote} was rejected (drop branch still published)")


def _sync_jj(
    repo_path: Path,
    target: str,
    node_id: str,
    remotes: list[str],
    local_tip: RefTip | None,
    drop_tips: list[RefTip],
    remote_target_tips: list[RefTip],
    conflict_capable: bool,
) -> None:
    """The jj-backend half of `sync`: reduce, integrate once, then publish to each remote if allowed.

    Args:
        repo_path: The repository's working directory.
        target: The sync target name.
        node_id: This node's id.
        remotes: The remotes to publish to (design.md §12.4).
        local_tip: The local target's current tip, if any.
        drop_tips: Local and remote drop-branch tips to merge in.
        remote_target_tips: Remote peers' direct target-bookmark tips to
            merge in (design.md §12.2 step 6) — distinct from `drop_tips`,
            since a peer may have advanced `target` directly without ever
            publishing a drop branch.
        conflict_capable: Whether the remotes in `remotes` may receive an
            unresolved conflict, applied uniformly to all of them (the
            node registry's per-remote `conflict_capable` from
            `.jjsync.toml`'s `[nodes.*]` tables isn't consulted yet — this
            flag is a blunter, CLI-wide override until a caller needs
            per-remote granularity).

    Raises:
        click.ClickException: If there's nothing to sync (`local_tip` is
            `None` and both `drop_tips` and `remote_target_tips` are
            empty).

    A single remaining head after `reduce_to_heads` fast-forwards the
    bookmark instead of creating a redundant merge commit (design.md
    §12.2 steps 6-7). One integration is built regardless of how many
    remotes there are (design.md §12.2 step 8 — a single integration
    revision, not one per remote); its result is then routed to every
    remote via `build_publish_plan` (design.md §14.2, §21 step 7): clean
    results go to all of them, a conflicted result only to the ones marked
    conflict-capable, and the rest are reported as blocked.
    """
    # design.md §12.2 step 6-7: candidates are the local target, every drop
    # tip, and every remote target tip, reduced to a minimal antichain of
    # heads before integrating.
    candidate_ids = list(
        dict.fromkeys(
            ([local_tip.commit_id] if local_tip else [])
            + [t.commit_id for t in drop_tips]
            + [t.commit_id for t in remote_target_tips]
        )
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

    destinations = [
        PublishDestination(
            remote=remote,
            node_id=remote,
            node_kind="jj" if conflict_capable else "unknown",
            conflict_capable=conflict_capable,
        )
        for remote in remotes
    ]
    plan = build_publish_plan(destinations, conflicted=conflicted)

    for remote in plan.clean_drop_refs:
        result = publish(repo_path, remote=remote, node_id=node_id, target=target, commit=commit_id)
        click.echo(f"Synced {target} to {remote}: {result.drop_ref}")
    for remote in plan.conflict_drop_refs:
        ref = jj_backend.publish_conflicted(
            repo_path, remote=remote, node_id=node_id, target=target, commit=commit_id
        )
        click.echo(f"Synced {target} to {remote} (conflicted, published to conflict-capable peer): {ref}")
    if plan.blocked:
        click.echo(
            f"Integration has conflicts; not published to {', '.join(plan.blocked)} "
            "(conflict_policy=no-publish)"
        )
        click.echo(f"  Next: resolve conflicts in {target!r} locally")


@cli.group()
def nodes() -> None:
    """Inspect the ``.jjsync.toml`` node registry (design.md §11)."""


@nodes.command("list")
def nodes_list() -> None:
    """Print the configured node registry (design.md §11 `jjsync nodes list`).
    \f

    Raises:
        click.ClickException: If there's no ``.jjsync.toml`` in the current
            directory.
    """
    repo_path = Path.cwd()
    config_path = repo_path / ".jjsync.toml"
    if not config_path.exists():
        raise click.ClickException(f"no node registry: add [nodes.*] tables to {config_path}")
    registry = parse_node_registry(config_path.read_text())
    render_node_list_report(Console(), nodes=registry)


def main() -> None:
    """Console-script entry point (see `pyproject.toml`'s `[project.scripts]`)."""
    cli()


if __name__ == "__main__":
    main()
