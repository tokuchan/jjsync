import subprocess
from pathlib import Path

from jjsync.refs import encode_target


def _jj(repo_path: Path, args: list[str]) -> str:
    result = subprocess.run(["jj", *args], cwd=repo_path, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"jj {' '.join(args)} failed: {result.stderr}")
    return result.stdout


def integrate(repo_path: Path, target: str, candidate_revisions: list[str]) -> tuple[str, bool]:
    _jj(repo_path, ["new", *candidate_revisions, "-m", f"integrate {target}"])
    commit_id = _jj(repo_path, ["log", "--no-graph", "-r", "@", "-T", "commit_id"]).strip()
    conflicted = (
        _jj(repo_path, ["log", "--no-graph", "-r", "@", "-T", 'if(conflict, "true", "false")']).strip()
        == "true"
    )
    _jj(repo_path, ["bookmark", "set", target, "-r", "@"])
    return commit_id, conflicted


def fast_forward(repo_path: Path, target: str, commit: str) -> None:
    _jj(repo_path, ["bookmark", "set", target, "-r", commit])


def publish_conflicted(repo_path: Path, remote: str, node_id: str, target: str, commit: str) -> str:
    # design.md §9.3/§14.2: conflicted jj commits go in a distinct
    # jj-conflicts/ namespace, never refs/heads/synced/...
    #
    # The local bookmark is still created through jj (§7.1: local mutation
    # goes through jj). The push itself uses plain `git push`, not `jj git
    # push`: jj 0.40 hard-refuses to push any commit with unresolved
    # conflicts ("Won't push commit ... since it has conflicts") with no
    # override flag, which would make this feature unimplementable via jj's
    # own push path. A conflicted jj revision is still a real, valid git
    # commit object underneath (design.md §4.2), so pushing it at the git
    # transport level is safe — the conflict-capability gate that matters is
    # which *nodes* receive this ref, enforced by publish planning
    # (design.md §14.2), not the push mechanism itself.
    bookmark_name = f"jj-conflicts/{node_id}/{encode_target(target)}"
    conflict_ref = f"refs/heads/{bookmark_name}"
    _jj(repo_path, ["bookmark", "create", bookmark_name, "-r", commit])
    subprocess.run(["git", "push", "-q", remote, f"{commit}:{conflict_ref}"], cwd=repo_path, check=True)
    return bookmark_name
