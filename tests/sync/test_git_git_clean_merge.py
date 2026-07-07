import subprocess
from pathlib import Path

import pytest

from jjsync.backend.git_backend import integrate
from support.repo_builders import checkout, checkout_new_branch, commit_file, make_drop_branch


@pytest.mark.integration
def test_git_git_clean_merge(git_repo: Path):
    checkout_new_branch(git_repo, "temp")
    commit_file(git_repo, "other.txt", "from drop sender\n", "commit on temp")
    make_drop_branch(git_repo, sender_id="laptop", encoded_target="main", ref="temp")
    checkout(git_repo, "main")
    commit_file(git_repo, "main-only.txt", "from local\n", "commit on main")

    merged_commit = integrate(git_repo, target="main", candidate_refs=["refs/heads/synced/laptop/main"])

    assert (git_repo / "other.txt").exists()
    assert (git_repo / "main-only.txt").exists()
    assert merged_commit != ""
    # postcondition: `target` branch itself now points at the returned commit
    main_tip = subprocess.run(
        ["git", "rev-parse", "main"], cwd=git_repo, capture_output=True, text=True, check=True
    ).stdout.strip()
    assert main_tip == merged_commit
