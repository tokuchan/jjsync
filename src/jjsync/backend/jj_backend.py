import subprocess
from pathlib import Path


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
