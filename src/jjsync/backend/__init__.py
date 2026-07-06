import subprocess
from pathlib import Path
from typing import Literal


def detect_backend(repo_path: Path) -> Literal["jj", "git"]:
    try:
        result = subprocess.run(
            ["jj", "root"], cwd=repo_path, capture_output=True, text=True
        )
    except FileNotFoundError:
        return "git"
    return "jj" if result.returncode == 0 else "git"
