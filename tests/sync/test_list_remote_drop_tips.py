from pathlib import Path

import pytest

from jjsync.backend.git_backend import list_remote_drop_tips
from support.repo_builders import add_remote, fetch, init_git_repo, make_drop_branch


@pytest.mark.integration
def test_lists_a_peers_drop_branch_after_fetch(git_repo: Path, tmp_path: Path):
    peer_repo = init_git_repo(tmp_path / "peer")
    make_drop_branch(peer_repo, sender_id="laptop", encoded_target="main")
    add_remote(git_repo, "peer", peer_repo)
    fetch(git_repo, "peer")

    tips = list_remote_drop_tips(git_repo, remote="peer", target="main")

    assert len(tips) == 1
    assert tips[0].source == "drop"
    assert tips[0].sender_id == "laptop"
    assert tips[0].target == "main"
