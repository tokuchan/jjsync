"""Read-only repo/config health checks (design.md §11 `jjsync doctor`)."""

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from jjsync.backend import detect_backend
from jjsync.config import parse_node_registry, parse_project_config


@dataclass(frozen=True)
class DoctorCheck:
    """One diagnostic check's outcome.

    Attributes:
        name: A short, human-readable label for the check.
        status: ``"ok"`` if the check passed, ``"warn"`` for a non-fatal
            issue (e.g. missing optional config), ``"fail"`` for a problem
            that blocks other commands from working.
        detail: A one-line explanation shown alongside the status.
    """

    name: str
    status: Literal["ok", "warn", "fail"]
    detail: str


def run_doctor_checks(repo_path: Path) -> list[DoctorCheck]:
    """Run every doctor check against `repo_path`.

    Args:
        repo_path: The directory to check.

    Returns:
        One `DoctorCheck` per check, in a fixed, stable order.

    Postconditions:
        The overall command should exit non-zero iff any returned check
        has ``status == "fail"`` — a caller enforces that, this function
        only reports.
    """
    checks = [_check_git_binary(), _check_git_worktree(repo_path)]
    if checks[-1].status == "fail":
        # Every later check assumes a working git repo (backend detection
        # shells out to `jj root`/reads git refs) -- stop here rather than
        # produce a wall of confusing follow-on failures.
        return checks
    checks.append(_check_jj_binary())
    checks.append(_check_backend(repo_path))
    checks.extend(_check_config(repo_path))
    return checks


def _check_git_binary() -> DoctorCheck:
    found = shutil.which("git") is not None
    return DoctorCheck("git binary", "ok" if found else "fail", "found on PATH" if found else "not on PATH")


def _check_jj_binary() -> DoctorCheck:
    found = shutil.which("jj") is not None
    detail = "found on PATH" if found else "not on PATH (git backend only)"
    return DoctorCheck("jj binary", "ok" if found else "warn", detail)


def _check_git_worktree(repo_path: Path) -> DoctorCheck:
    result = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=repo_path,
        capture_output=True,
        text=True,
    )
    ok = result.returncode == 0 and result.stdout.strip() == "true"
    detail = "is a git repository" if ok else "is not a git repository"
    return DoctorCheck("git repository", "ok" if ok else "fail", detail)


def _check_backend(repo_path: Path) -> DoctorCheck:
    backend = detect_backend(repo_path)
    return DoctorCheck("backend", "ok", backend)


def _check_config(repo_path: Path) -> list[DoctorCheck]:
    config_path = repo_path / ".jjsync.toml"
    if not config_path.exists():
        return [DoctorCheck(".jjsync.toml", "warn", "not found (use --node-id/--remote instead)")]
    toml_text = config_path.read_text()
    checks = [DoctorCheck(".jjsync.toml", "ok", "found")]
    try:
        node_id = parse_project_config(toml_text).node_id
        checks.append(DoctorCheck("node_id", "ok", node_id))
    except ValueError as e:
        checks.append(DoctorCheck("node_id", "warn", str(e)))
    try:
        registry = parse_node_registry(toml_text)
        checks.append(DoctorCheck("node registry", "ok", f"{len(registry)} node(s) configured"))
    except ValueError as e:
        checks.append(DoctorCheck("node registry", "fail", str(e)))
    return checks
