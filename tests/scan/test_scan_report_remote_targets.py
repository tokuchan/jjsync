from pathlib import Path

import pytest

from jjsync.backend.git_backend import list_remote_target_tips
from support.repo_builders import add_remote, fetch, init_git_repo


@pytest.mark.integration
def test_lists_remote_tracking_target_tip(git_repo: Path, tmp_path: Path):
    remote_repo = init_git_repo(tmp_path / "remote")
    add_remote(git_repo, "origin", remote_repo)
    fetch(git_repo, "origin")

    tips = list_remote_target_tips(git_repo, target="main")

    assert len(tips) == 1
    assert tips[0].remote == "origin"
    assert tips[0].source == "remote-target"
    assert tips[0].target == "main"
