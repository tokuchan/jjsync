from pathlib import Path

import pytest

from jjsync.backend.git_backend import scan_tips
from support.repo_builders import add_remote, fetch, init_git_repo


@pytest.mark.integration
def test_scan_tips_classifies_remote_target_relationship_to_local(git_repo: Path, tmp_path: Path):
    remote_repo = init_git_repo(tmp_path / "remote")
    add_remote(git_repo, "origin", remote_repo)
    fetch(git_repo, "origin")

    tips = scan_tips(git_repo, target="main")

    remote_tip = next(t for t in tips if t.source == "remote-target")
    assert remote_tip.relationship == "same"
