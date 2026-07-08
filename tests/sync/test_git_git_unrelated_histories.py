from pathlib import Path

import pytest

from jjsync.backend.git_backend import integrate
from support.repo_builders import add_remote, fetch, init_git_repo, make_drop_branch


@pytest.mark.integration
def test_integrate_merges_genuinely_independent_repos(git_repo: Path, tmp_path: Path):
    # git_repo and peer_repo must NOT share a common ancestor -- the normal,
    # expected case for this tool (design.md borrows git-annex's sync model
    # specifically for independently-created nodes). Distinct filenames so
    # allowing unrelated histories doesn't also introduce a real add/add
    # content conflict on top of it.
    peer_repo = init_git_repo(tmp_path / "peer", filename="PEER.md", content="from peer\n")
    make_drop_branch(peer_repo, sender_id="laptop", encoded_target="main")
    add_remote(git_repo, "peer", peer_repo)
    fetch(git_repo, "peer")

    merged_commit = integrate(
        git_repo, target="main", candidate_refs=["refs/remotes/peer/synced/laptop/main"]
    )

    assert merged_commit != ""
    assert (git_repo / "README.md").exists()
    assert (git_repo / "PEER.md").exists()
