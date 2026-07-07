"""Backend detection (design.md §7): choose JjBackend vs GitBackend."""

import subprocess
from pathlib import Path
from typing import Literal


def detect_backend(repo_path: Path) -> Literal["jj", "git"]:
    """Determine whether `repo_path` is jj-managed or a plain Git repo.

    Runs ``jj root`` in `repo_path`: success means jj manages the repo
    (design.md §7.1); a non-zero exit, or `jj` not being installed at all,
    means fall back to treating it as a plain Git repo (design.md §7.2).

    Args:
        repo_path: The repository's working directory.

    Returns:
        ``"jj"`` if `repo_path` is a jj repo, otherwise ``"git"``.
    """
    try:
        result = subprocess.run(
            ["jj", "root"], cwd=repo_path, capture_output=True, text=True
        )
    except FileNotFoundError:
        return "git"
    return "jj" if result.returncode == 0 else "git"
