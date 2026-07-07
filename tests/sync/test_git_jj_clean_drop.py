from pathlib import Path

import pytest

from jjsync.backend.jj_backend import integrate
from support.markers import requires_jj
from support.repo_builders import add_remote, commit_file, fetch, init_git_repo, make_drop_branch


@pytest.mark.integration
@requires_jj
def test_git_jj_clean_drop_integration(jj_repo: Path, tmp_path: Path):
    peer_repo = init_git_repo(tmp_path / "peer")
    peer_commit = commit_file(peer_repo, "from-peer.txt", "hi\n", "peer commit")
    make_drop_branch(peer_repo, sender_id="laptop", encoded_target="main", ref=peer_commit)
    add_remote(jj_repo, "peer", peer_repo)
    fetch(jj_repo, "peer")

    commit_id, conflicted = integrate(
        jj_repo, target="main", candidate_revisions=["main", "refs/remotes/peer/synced/laptop/main"]
    )

    assert conflicted is False
    assert (jj_repo / "from-peer.txt").exists()
    assert commit_id != ""
