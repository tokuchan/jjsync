"""Real git/jj repo builders for integration tests — see ADR 0002."""

import os
import subprocess
from pathlib import Path

# Fixed identity/dates so real git commit hashes are reproducible when repo
# construction (content, message, git version) doesn't change — the regex
# scrubber in approval tests is the safety net for when it does.
FROZEN_GIT_ENV = {
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
    "GIT_AUTHOR_DATE": "2020-01-01T00:00:00+00:00",
    "GIT_COMMITTER_DATE": "2020-01-01T00:00:00+00:00",
}


def _run(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> str:
    """Run `cmd` in `cwd` with `FROZEN_GIT_ENV` merged in; return stdout."""
    full_env = {**os.environ, **FROZEN_GIT_ENV, **(env or {})}
    result = subprocess.run(cmd, cwd=cwd, env=full_env, check=True, capture_output=True, text=True)
    return result.stdout


def init_git_repo(path: Path, filename: str = "README.md", content: str = "hello\n") -> Path:
    """Create a plain git repo at `path` with one commit.

    `filename`/`content` default to fixed values so two `init_git_repo` calls
    with default arguments (plus `FROZEN_GIT_ENV`'s fixed identity/dates)
    produce byte-identical initial commits -- most fixtures want that
    shared-ancestry convenience. Pass a distinct `filename` when a test needs
    two repos with genuinely unrelated histories that still merge cleanly
    (e.g. proving `git_backend.integrate` handles real independently-created
    nodes, not just accidentally-identical fixture repos) -- a distinct
    `content` alone would still collide on the same path.
    """
    path.mkdir(parents=True, exist_ok=True)
    _run(["git", "init", "-q", "-b", "main"], cwd=path)
    # Throwaway fixture repo: don't inherit the host's commit.gpgsign, or this
    # would fail on any machine (or CI runner) without a usable gpg agent.
    _run(["git", "config", "commit.gpgsign", "false"], cwd=path)
    (path / filename).write_text(content)
    _run(["git", "add", filename], cwd=path)
    _run(["git", "commit", "-q", "-m", "initial commit"], cwd=path)
    return path


# Passed as --config flags (not `jj config set`) so fixture repos never touch
# ~/.config/jj — that path doesn't exist / isn't writable on every machine (or
# CI runner) this suite runs on.
JJ_IDENTITY_ARGS = [
    "--config",
    "user.name=Test",
    "--config",
    "user.email=test@example.com",
]


def init_jj_repo(path: Path) -> Path:
    """Create a colocated jj repo at `path`, "main" bookmark, one commit (README.md)."""
    path.mkdir(parents=True, exist_ok=True)
    _run(["jj", "git", "init", "--colocate"], cwd=path)
    (path / "README.md").write_text("hello\n")
    _run(["jj", *JJ_IDENTITY_ARGS, "bookmark", "create", "main", "-r", "@"], cwd=path)
    _run(["jj", *JJ_IDENTITY_ARGS, "commit", "-m", "initial commit"], cwd=path)
    return path


def jj_new_commit(repo_path: Path, parent_rev: str, filename: str, content: str, message: str) -> str:
    """Create a new jj commit as a child of `parent_rev`; return its commit id."""
    _run(["jj", *JJ_IDENTITY_ARGS, "new", parent_rev, "-m", message], cwd=repo_path)
    (repo_path / filename).write_text(content)
    return _run(
        ["jj", *JJ_IDENTITY_ARGS, "log", "--no-graph", "-r", "@", "-T", "commit_id"], cwd=repo_path
    ).strip()


def jj_commit_id(repo_path: Path, revset: str) -> str:
    """Resolve a jj revset expression to its commit id."""
    return _run(
        ["jj", *JJ_IDENTITY_ARGS, "log", "--no-graph", "-r", revset, "-T", "commit_id"], cwd=repo_path
    ).strip()


def jj_advance_bookmark(repo_path: Path, bookmark: str, filename: str, content: str, message: str) -> str:
    """Move `bookmark` to a new child commit with the given file content; return its commit id."""
    _run(["jj", *JJ_IDENTITY_ARGS, "new", bookmark, "-m", message], cwd=repo_path)
    (repo_path / filename).write_text(content)
    _run(["jj", *JJ_IDENTITY_ARGS, "bookmark", "set", bookmark, "-r", "@"], cwd=repo_path)
    return jj_commit_id(repo_path, bookmark)


def checkout_new_branch(repo_path: Path, branch: str) -> None:
    """``git checkout -b branch``."""
    _run(["git", "checkout", "-q", "-b", branch], cwd=repo_path)


def checkout(repo_path: Path, branch: str) -> None:
    """``git checkout branch``."""
    _run(["git", "checkout", "-q", branch], cwd=repo_path)


def commit_file(repo_path: Path, filename: str, content: str, message: str) -> str:
    """Write `filename`, git add + commit it; return the new commit's sha."""
    (repo_path / filename).write_text(content)
    _run(["git", "add", filename], cwd=repo_path)
    _run(["git", "commit", "-q", "-m", message], cwd=repo_path)
    return _run(["git", "rev-parse", "HEAD"], cwd=repo_path).strip()


def add_remote(repo_path: Path, name: str, remote_path: Path) -> None:
    """``git remote add name remote_path``."""
    _run(["git", "remote", "add", name, str(remote_path)], cwd=repo_path)


def fetch(repo_path: Path, remote_name: str) -> None:
    """``git fetch remote_name``."""
    _run(["git", "fetch", "-q", remote_name], cwd=repo_path)


def make_drop_branch(repo_path: Path, sender_id: str, encoded_target: str, ref: str = "HEAD") -> None:
    """Create ``refs/heads/synced/<sender_id>/<encoded_target>`` pointing at `ref`."""
    branch = f"refs/heads/synced/{sender_id}/{encoded_target}"
    _run(["git", "update-ref", branch, ref], cwd=repo_path)


def delete_branch(repo_path: Path, branch: str) -> None:
    """``git branch -D branch`` -- delete a local branch outright."""
    _run(["git", "branch", "-D", branch], cwd=repo_path)
