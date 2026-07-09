from pathlib import Path

import pytest

from jjsync.backend.git_backend import fetch, list_remote_drop_tips
from support.repo_builders import add_remote, delete_branch, init_git_repo, make_drop_branch


@pytest.mark.integration
def test_fetch_prunes_a_drop_branch_deleted_on_the_remote(git_repo: Path, tmp_path: Path):
    peer = init_git_repo(tmp_path / "peer")
    make_drop_branch(peer, sender_id="laptop", encoded_target="main")
    add_remote(git_repo, "peer", peer)
    fetch(git_repo, "peer")
    assert list_remote_drop_tips(git_repo, "peer", "main")

    delete_branch(peer, "synced/laptop/main")
    fetch(git_repo, "peer")

    assert list_remote_drop_tips(git_repo, "peer", "main") == []
