"""jj-native mutation: integrate and publish via jj, not git (design.md §7.1).

design.md §15.2: "In JjBackend, do not run git merge, git commit, git push
for mutation. Use jj new, jj bookmark set, jj git push." `integrate` and
`fast_forward` follow that. `publish_conflicted` is the one deliberate
exception — see its docstring for why.
"""

import subprocess
from pathlib import Path

from jjsync.refs import encode_target


def _jj(repo_path: Path, args: list[str]) -> str:
    """Run a jj subcommand in `repo_path`, returning stdout.

    Raises:
        RuntimeError: If the command exits non-zero.
    """
    result = subprocess.run(["jj", *args], cwd=repo_path, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"jj {' '.join(args)} failed: {result.stderr}")
    return result.stdout


def is_conflicted(repo_path: Path, revision: str) -> bool:
    """Check whether `revision` is a conflicted commit (design.md §4.2).

    Args:
        repo_path: The repository's working directory.
        revision: A bookmark name, commit id, or any jj-resolvable revset.

    Returns:
        Whether jj represents `revision` as conflicted.

    Preconditions:
        `revision` must already be resolvable in `repo_path`.
    """
    return (
        _jj(repo_path, ["log", "--no-graph", "-r", revision, "-T", 'if(conflict, "true", "false")']).strip()
        == "true"
    )


def integrate(repo_path: Path, target: str, candidate_revisions: list[str]) -> tuple[str, bool]:
    """Merge candidate revisions via ``jj new`` and move the target bookmark.

    Args:
        repo_path: The repository's working directory.
        target: The bookmark to move to the resulting commit.
        candidate_revisions: The revisions to merge (bookmark names, commit
            ids, or git ref paths — jj resolves all three).

    Returns:
        A ``(commit_id, conflicted)`` pair: the resulting commit, and
        whether jj represents it as conflicted (design.md §4.2 — a
        conflicted commit is still a real, valid commit, not a failure).

    Preconditions:
        Every revision in `candidate_revisions` must already be resolvable
        in `repo_path`. This function does not implicitly include the
        current `target` tip as a merge parent — unlike
        `jjsync.backend.git_backend.integrate`, which checks out `target`
        first, this one only merges exactly what it's given. If the merge
        result wouldn't descend from the current `target` position, jj's
        own bookmark-safety check refuses the move (see Raises) rather
        than silently discarding local progress — so callers who want
        local progress preserved must pass the current target tip as one
        of `candidate_revisions` themselves; this function will not do it
        for them, but it also won't quietly lose it.

    Postconditions:
        On return, `target` bookmark points at the returned commit id.

    Raises:
        RuntimeError: If any underlying jj command fails, including the
            final bookmark move when the merge result doesn't descend from
            `target`'s current position ("Refusing to move bookmark
            backwards or sideways").
    """
    _jj(repo_path, ["new", *candidate_revisions, "-m", f"integrate {target}"])
    commit_id = _jj(repo_path, ["log", "--no-graph", "-r", "@", "-T", "commit_id"]).strip()
    conflicted = is_conflicted(repo_path, "@")
    _jj(repo_path, ["bookmark", "set", target, "-r", "@"])
    target_tip = _jj(repo_path, ["log", "--no-graph", "-r", target, "-T", "commit_id"]).strip()
    assert target_tip == commit_id, (
        f"integrate postcondition violated: {target!r} points at {target_tip}, "
        f"not returned commit {commit_id}"
    )
    return commit_id, conflicted


def fast_forward(repo_path: Path, target: str, commit: str) -> None:
    """Move `target` bookmark directly to `commit`, without creating a merge commit.

    Args:
        repo_path: The repository's working directory.
        target: The bookmark to move.
        commit: The commit to move it to.

    Preconditions:
        `commit` must already be resolvable in `repo_path`.

    Postconditions:
        On return, `target` bookmark points at `commit`.
    """
    _jj(repo_path, ["bookmark", "set", target, "-r", commit])


def resolve(repo_path: Path, target: str, tool: str | None = None) -> None:
    """Resolve `target`'s conflicts via ``jj resolve`` (design.md §11.4).

    Args:
        repo_path: The repository's working directory.
        target: The bookmark whose revision to resolve.
        tool: The merge tool name to pass as ``jj resolve --tool``. jj's
            built-in ``:ours``/``:theirs`` names need no external config
            and are useful for scripted/non-interactive resolution; any
            other name must already be configured under
            ``[merge-tools.<name>]``. `None` uses jj's own configured
            default tool, which is normally interactive.

    Preconditions:
        `target` must already be resolvable in `repo_path`.

    Postconditions:
        On return, `target` no longer points at a conflicted commit,
        and jj has already moved the bookmark to the resolved revision
        (jj's own behavior when resolving a commit a bookmark points at).

    Raises:
        RuntimeError: If ``jj resolve`` fails — e.g. the tool exits
            without resolving every conflict.
    """
    args = ["resolve", "-r", target]
    if tool is not None:
        args += ["--tool", tool]
    _jj(repo_path, args)


def publish_conflicted(repo_path: Path, remote: str, node_id: str, target: str, commit: str) -> str:
    """Publish a conflicted jj integration to a conflict-capable peer.

    Creates a local jj bookmark under the ``jj-conflicts/`` namespace
    (design.md §9.3) and pushes it — deliberately via plain ``git push``,
    not ``jj git push``: jj 0.40 hard-refuses to push any commit with
    unresolved conflicts ("Won't push commit ... since it has conflicts"),
    with no override flag, which would make this design.md §14.2 feature
    unimplementable via jj's own push path. A conflicted jj revision is
    still a real, valid git commit object underneath (design.md §4.2), so
    pushing it at the git transport level is safe — the actual safety gate
    is which *nodes* get told about this ref at all, enforced by
    `jjsync.publish.build_publish_plan`, not the push mechanism itself.

    Args:
        repo_path: The repository's working directory.
        remote: The (conflict-capable) remote to push to.
        node_id: This node's id, used in the bookmark/ref name.
        target: The sync target name.
        commit: The conflicted commit to publish.

    Returns:
        The bookmark name created, e.g. ``"jj-conflicts/asgard/main"``.

    Preconditions:
        `commit` must already exist in `repo_path`; the caller is
        responsible for having already established that `remote` is
        conflict-capable (this function does not check).

    Postconditions:
        On return, `remote`'s ``refs/heads/jj-conflicts/<node_id>/<encoded target>``
        points at `commit`.
    """
    bookmark_name = f"jj-conflicts/{node_id}/{encode_target(target)}"
    conflict_ref = f"refs/heads/{bookmark_name}"
    _jj(repo_path, ["bookmark", "create", bookmark_name, "-r", commit])
    subprocess.run(["git", "push", "-q", remote, f"{commit}:{conflict_ref}"], cwd=repo_path, check=True)
    return bookmark_name
