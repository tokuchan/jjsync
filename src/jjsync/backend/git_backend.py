"""Git-backend ref discovery, fetch, integrate, and publish (design.md §7.2, §13).

These functions operate through real git plumbing/porcelain subprocesses.
They also work unchanged against a colocated jj repo, since jj exports its
bookmarks as real git refs — see `jjsync.backend.jj_backend` for the
jj-native mutation path (design.md §7.1/§15.2 require jj mutation to go
through jj, not git, but *reading* refs via git plumbing is fine for either
backend).
"""

import dataclasses
import re
import subprocess
from pathlib import Path
from typing import Literal

from jjsync.model import RefTip
from jjsync.refs import decode_target, encode_target

_DROP_BRANCH_RE = re.compile(r"^refs/heads/synced/(?P<sender_id>[^/]+)/(?P<encoded_target>.+)$")
_REMOTE_TARGET_RE = re.compile(r"^refs/remotes/(?P<remote>[^/]+)/(?P<target>.+)$")


def _remote_drop_branch_re(remote: str) -> re.Pattern[str]:
    """Build the drop-branch-under-one-remote regex used by `list_remote_drop_tips`."""
    return re.compile(
        rf"^refs/remotes/{re.escape(remote)}/synced/(?P<sender_id>[^/]+)/(?P<encoded_target>.+)$"
    )


class GitMergeConflict(Exception):
    """Raised by `integrate` when the merge leaves real conflicts.

    The repo is left in Git's own conflict state (design.md §13.2) rather
    than aborted — the caller (or the user) resolves it with plain git.
    """


class FetchFailed(Exception):
    """Raised by `fetch` when the remote can't be reached or fetch otherwise fails."""


def fetch(repo_path: Path, remote: str) -> None:
    """Fetch `remote` into `repo_path`.

    Args:
        repo_path: The repository's working directory.
        remote: The remote's name (as configured via `git remote add`).

    Raises:
        FetchFailed: If ``git fetch`` exits non-zero (offline remote,
            unknown remote name, etc.) — wraps the raw subprocess failure
            so callers get a clean, typed error instead of a bare
            `subprocess.CalledProcessError` (design.md §19.3).

    ``--prune`` (design.md §11.2) removes local remote-tracking refs whose
    branch no longer exists on `remote` — without it, a drop branch
    deleted on the remote would keep being read back by
    `list_remote_drop_tips` forever, letting `reduce_to_heads` resurrect
    abandoned work that both sides have already moved past.
    """
    result = subprocess.run(
        ["git", "fetch", "-q", "--prune", remote], cwd=repo_path, capture_output=True, text=True
    )
    if result.returncode != 0:
        raise FetchFailed(f"fetch from {remote!r} failed: {result.stderr.strip()}")


@dataclasses.dataclass(frozen=True)
class PublishResult:
    """The outcome of a `publish` call.

    Attributes:
        drop_ref: The drop-branch ref that was pushed (the reliable
            transport — always attempted and, if this object exists,
            always succeeded).
        direct_push_rejected: Whether the best-effort direct push of the
            target branch itself was rejected (e.g. a non-bare remote with
            that branch checked out). This is never fatal on its own —
            see `publish`.
    """

    drop_ref: str
    direct_push_rejected: bool


def publish(repo_path: Path, remote: str, node_id: str, target: str, commit: str) -> PublishResult:
    """Publish a clean integration result: drop branch, then best-effort direct push.

    Args:
        repo_path: The repository's working directory.
        remote: The remote to push to.
        node_id: This node's id, used in the drop-branch ref name.
        target: The sync target name.
        commit: The commit to publish.

    Returns:
        A `PublishResult` describing what happened.

    Preconditions:
        `commit` must already exist in `repo_path`'s object store.

    Postconditions:
        On return, `remote`'s ``refs/heads/synced/<node_id>/<encoded target>``
        points at `commit`. The direct branch push is attempted but its
        failure does not raise — see `PublishResult.direct_push_rejected`
        (design.md §13.1 step 11: the direct push is a convenience, not the
        reliable transport).
    """
    encoded_target = encode_target(target)
    drop_ref = f"refs/heads/synced/{node_id}/{encoded_target}"
    subprocess.run(["git", "update-ref", drop_ref, commit], cwd=repo_path, check=True)
    subprocess.run(["git", "push", "-q", remote, drop_ref], cwd=repo_path, check=True)

    # design.md §13.1 step 11: a non-bare/checked-out remote may reject the
    # direct push — that's a convenience push, not the reliable transport, so
    # it must not fail the overall publish once the drop branch is through.
    direct_push = subprocess.run(
        ["git", "push", "-q", remote, f"{commit}:refs/heads/{target}"],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    return PublishResult(drop_ref=drop_ref, direct_push_rejected=direct_push.returncode != 0)


def list_ref_tips(repo_path: Path, target: str) -> list[RefTip]:
    """List the local target branch tip and any local sender-scoped drop branches.

    Args:
        repo_path: The repository's working directory.
        target: The sync target name.

    Returns:
        A `RefTip` for the local ``refs/heads/<target>`` branch if it
        exists, plus one `RefTip` per local
        ``refs/heads/synced/<sender>/<encoded target>`` drop branch
        (design.md §5.3, §10).
    """
    result = subprocess.run(
        ["git", "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads/"],
        cwd=repo_path,
        capture_output=True,
        text=True,
        check=True,
    )
    encoded_target = encode_target(target)
    tips: list[RefTip] = []
    for line in result.stdout.splitlines():
        refname, commit_id = line.split(" ", 1)
        if refname == f"refs/heads/{target}":
            tips.append(
                RefTip(name=refname, commit_id=commit_id, source="local", sender_id=None, target=target)
            )
            continue
        match = _DROP_BRANCH_RE.match(refname)
        if match and match.group("encoded_target") == encoded_target:
            tips.append(
                RefTip(
                    name=refname,
                    commit_id=commit_id,
                    source="drop",
                    sender_id=match.group("sender_id"),
                    target=decode_target(match.group("encoded_target")),
                )
            )
    return tips


def list_remote_target_tips(repo_path: Path, target: str) -> list[RefTip]:
    """List every remote's direct target branch tip (after a fetch).

    Args:
        repo_path: The repository's working directory.
        target: The sync target name.

    Returns:
        One `RefTip` (source ``"remote-target"``) per
        ``refs/remotes/<remote>/<target>`` ref found, across all remotes.

    Preconditions:
        The relevant remote(s) must already have been fetched — this
        function only reads existing remote-tracking refs, it doesn't
        fetch.
    """
    result = subprocess.run(
        ["git", "for-each-ref", "--format=%(refname) %(objectname)", "refs/remotes/"],
        cwd=repo_path,
        capture_output=True,
        text=True,
        check=True,
    )
    tips: list[RefTip] = []
    for line in result.stdout.splitlines():
        refname, commit_id = line.split(" ", 1)
        match = _REMOTE_TARGET_RE.match(refname)
        if match and match.group("target") == target:
            tips.append(
                RefTip(
                    name=refname,
                    commit_id=commit_id,
                    source="remote-target",
                    sender_id=None,
                    target=target,
                    remote=match.group("remote"),
                )
            )
    return tips


def list_remote_drop_tips(repo_path: Path, remote: str, target: str) -> list[RefTip]:
    """List one remote's sender-scoped drop-branch tips (after a fetch).

    Args:
        repo_path: The repository's working directory.
        remote: The remote to look under.
        target: The sync target name.

    Returns:
        One `RefTip` (source ``"drop"``) per
        ``refs/remotes/<remote>/synced/<sender>/<encoded target>`` ref
        found (design.md §12.2 step 6).

    Preconditions:
        `remote` must already have been fetched.
    """
    result = subprocess.run(
        ["git", "for-each-ref", "--format=%(refname) %(objectname)", f"refs/remotes/{remote}/synced/"],
        cwd=repo_path,
        capture_output=True,
        text=True,
        check=True,
    )
    encoded_target = encode_target(target)
    pattern = _remote_drop_branch_re(remote)
    tips: list[RefTip] = []
    for line in result.stdout.splitlines():
        refname, commit_id = line.split(" ", 1)
        match = pattern.match(refname)
        if match and match.group("encoded_target") == encoded_target:
            tips.append(
                RefTip(
                    name=refname,
                    commit_id=commit_id,
                    source="drop",
                    sender_id=match.group("sender_id"),
                    target=decode_target(match.group("encoded_target")),
                    remote=remote,
                )
            )
    return tips


def find_stale_local_drop_refs(repo_path: Path, target: str) -> list[RefTip]:
    """Find local drop branches for `target` already absorbed into the local target (design.md §11 `cleanup`).

    Args:
        repo_path: The repository's working directory.
        target: The sync target name.

    Returns:
        Every local ``refs/heads/synced/<sender>/<encoded target>`` tip
        whose commit is already an ancestor of (or equal to) the local
        `target` branch's tip — i.e. carries no information `target`
        doesn't already have. Empty if there's no local `target` to
        compare against, or none qualify.

    Only ever considers local refs (`list_ref_tips`) — never touches
    remote-tracking drop refs, which `fetch`'s ``--prune`` already keeps
    in sync with what the remote itself has.
    """
    tips = list_ref_tips(repo_path, target)
    local_tip = next((t for t in tips if t.source == "local"), None)
    if local_tip is None:
        return []
    return [
        t for t in tips if t.source == "drop" and is_ancestor(repo_path, t.commit_id, local_tip.commit_id)
    ]


def delete_ref(repo_path: Path, refname: str) -> None:
    """Delete a local ref outright (design.md §11 `jjsync cleanup`).

    Args:
        repo_path: The repository's working directory.
        refname: The full ref name to delete (e.g.
            ``refs/heads/synced/laptop/main``).

    Preconditions:
        `refname` must already exist in `repo_path`.
    """
    subprocess.run(["git", "update-ref", "-d", refname], cwd=repo_path, check=True)


def is_ancestor(repo_path: Path, ancestor: str, descendant: str) -> bool:
    """Check whether `ancestor` is an ancestor of (or equal to) `descendant`.

    Args:
        repo_path: The repository's working directory.
        ancestor: The candidate ancestor commit.
        descendant: The candidate descendant commit.

    Returns:
        Whether `ancestor` is reachable from `descendant` (per
        ``git merge-base --is-ancestor``).

    Preconditions:
        Both commits must already exist in `repo_path`'s object store.
    """
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", ancestor, descendant],
        cwd=repo_path,
        capture_output=True,
    )
    return result.returncode == 0


def classify_relationship(
    repo_path: Path, local_commit: str, other_commit: str
) -> Literal["same", "ahead", "behind", "diverged"]:
    """Classify how `other_commit` relates to `local_commit` (design.md §17.1).

    Args:
        repo_path: The repository's working directory.
        local_commit: The local target's tip commit.
        other_commit: The commit being compared against it (typically a
            remote target or drop-branch tip).

    Returns:
        ``"same"`` if they're equal; ``"ahead"`` if `other_commit`
        descends from `local_commit`; ``"behind"`` if `local_commit`
        descends from `other_commit`; ``"diverged"`` if neither is an
        ancestor of the other.
    """
    if local_commit == other_commit:
        return "same"
    local_is_ancestor = is_ancestor(repo_path, local_commit, other_commit)
    other_is_ancestor = is_ancestor(repo_path, other_commit, local_commit)
    if other_is_ancestor and not local_is_ancestor:
        return "ahead"
    if local_is_ancestor and not other_is_ancestor:
        return "behind"
    return "diverged"


def integrate(repo_path: Path, target: str, candidate_refs: list[str]) -> str:
    """Merge `candidate_refs` into `target` via real ``git merge`` (design.md §13.1).

    Args:
        repo_path: The repository's working directory.
        target: The local branch to check out and merge into.
        candidate_refs: The refs (or commit ids) to merge — typically drop
            branches and/or remote-target tips.

    Returns:
        The resulting commit id, on a clean merge.

    Preconditions:
        `target` must already exist as a local branch; every ref in
        `candidate_refs` must already exist in `repo_path`'s object store.
        `candidate_refs` need not share a common ancestor with `target` —
        independently-created nodes are the normal case for this tool, so
        the merge always allows unrelated histories.

    Postconditions:
        On success (no `GitMergeConflict`), `target` points at the
        returned commit and the working tree is clean.

    Raises:
        GitMergeConflict: If the merge leaves real conflicts. The repo is
            left mid-merge (design.md §13.2) — not aborted — so the
            failure is inspectable/resolvable with plain git.
    """
    subprocess.run(["git", "checkout", "-q", target], cwd=repo_path, check=True)
    # --allow-unrelated-histories: independently-created nodes with no shared
    # ancestor are the normal case for this tool (design.md borrows
    # git-annex's sync model specifically for that), not an edge case --
    # without this, git refuses the merge outright before any real conflict
    # detection even runs.
    result = subprocess.run(
        ["git", "merge", "-q", "--no-edit", "--allow-unrelated-histories", *candidate_refs],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        # design.md §13.2: leave the repo in Git's own conflict state (do not
        # `merge --abort`) so the user can resolve it with plain git.
        raise GitMergeConflict(f"merge conflict integrating {candidate_refs} into {target}: {result.stdout}")
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo_path, capture_output=True, text=True, check=True
    )
    commit_id = head.stdout.strip()
    target_tip = subprocess.run(
        ["git", "rev-parse", target], cwd=repo_path, capture_output=True, text=True, check=True
    ).stdout.strip()
    assert target_tip == commit_id, (
        f"integrate postcondition violated: {target!r} points at {target_tip}, "
        f"not returned commit {commit_id}"
    )
    return commit_id


def scan_tips(repo_path: Path, target: str) -> list[RefTip]:
    """Compose local, drop, and classified remote-target tips for a scan report.

    Args:
        repo_path: The repository's working directory.
        target: The sync target name.

    Returns:
        `list_ref_tips`'s local and drop tips, plus `list_remote_target_tips`'s
        remote tips, each remote tip's `RefTip.relationship` filled in via
        `classify_relationship` against the local tip (or left `None` if
        there's no local tip to compare against).
    """
    tips = list_ref_tips(repo_path, target)
    remote_tips = list_remote_target_tips(repo_path, target)
    local_tip = next((t for t in tips if t.source == "local"), None)
    if local_tip is None:
        return tips + remote_tips
    classified = [
        dataclasses.replace(
            tip, relationship=classify_relationship(repo_path, local_tip.commit_id, tip.commit_id)
        )
        for tip in remote_tips
    ]
    return tips + classified
