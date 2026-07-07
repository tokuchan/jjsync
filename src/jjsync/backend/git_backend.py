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
    return re.compile(rf"^refs/remotes/{re.escape(remote)}/synced/(?P<sender_id>[^/]+)/(?P<encoded_target>.+)$")


class GitMergeConflict(Exception):
    pass


class FetchFailed(Exception):
    pass


def fetch(repo_path: Path, remote: str) -> None:
    result = subprocess.run(
        ["git", "fetch", "-q", remote], cwd=repo_path, capture_output=True, text=True
    )
    if result.returncode != 0:
        raise FetchFailed(f"fetch from {remote!r} failed: {result.stderr.strip()}")


@dataclasses.dataclass(frozen=True)
class PublishResult:
    drop_ref: str
    direct_push_rejected: bool


def publish(repo_path: Path, remote: str, node_id: str, target: str, commit: str) -> PublishResult:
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
    result = subprocess.run(
        ["git", "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads/"],
        cwd=repo_path,
        capture_output=True,
        text=True,
        check=True,
    )
    encoded_target = encode_target(target)
    tips = []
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
    result = subprocess.run(
        ["git", "for-each-ref", "--format=%(refname) %(objectname)", "refs/remotes/"],
        cwd=repo_path,
        capture_output=True,
        text=True,
        check=True,
    )
    tips = []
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
    result = subprocess.run(
        ["git", "for-each-ref", "--format=%(refname) %(objectname)", f"refs/remotes/{remote}/synced/"],
        cwd=repo_path,
        capture_output=True,
        text=True,
        check=True,
    )
    encoded_target = encode_target(target)
    pattern = _remote_drop_branch_re(remote)
    tips = []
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


def _is_ancestor(repo_path: Path, ancestor: str, descendant: str) -> bool:
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", ancestor, descendant],
        cwd=repo_path,
        capture_output=True,
    )
    return result.returncode == 0


def classify_relationship(
    repo_path: Path, local_commit: str, other_commit: str
) -> Literal["same", "ahead", "behind", "diverged"]:
    if local_commit == other_commit:
        return "same"
    local_is_ancestor = _is_ancestor(repo_path, local_commit, other_commit)
    other_is_ancestor = _is_ancestor(repo_path, other_commit, local_commit)
    if other_is_ancestor and not local_is_ancestor:
        return "ahead"
    if local_is_ancestor and not other_is_ancestor:
        return "behind"
    return "diverged"


def integrate(repo_path: Path, target: str, candidate_refs: list[str]) -> str:
    subprocess.run(["git", "checkout", "-q", target], cwd=repo_path, check=True)
    result = subprocess.run(
        ["git", "merge", "-q", "--no-edit", *candidate_refs],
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
    return head.stdout.strip()


def scan_tips(repo_path: Path, target: str) -> list[RefTip]:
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
