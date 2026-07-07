from pathlib import Path

import pytest

from jjsync.backend.git_backend import list_ref_tips, publish
from jjsync.backend.jj_backend import integrate
from support.markers import requires_jj
from support.repo_builders import add_remote, init_git_repo, jj_new_commit


@pytest.mark.integration
@requires_jj
def test_jj_git_clean_merge(jj_repo: Path, tmp_path: Path):
    # A clean jj integration is a perfectly ordinary git commit underneath,
    # so it publishes to a plain Git peer through the same drop-branch
    # publish() used for git-git sync (design.md §12.4).
    peer_repo = init_git_repo(tmp_path / "peer")
    add_remote(jj_repo, "peer", peer_repo)

    other_commit = jj_new_commit(jj_repo, "main-", "other.txt", "from other\n", "other change")
    commit_id, conflicted = integrate(jj_repo, target="main", candidate_revisions=["main", other_commit])
    assert conflicted is False

    publish(jj_repo, remote="peer", node_id="asgard", target="main", commit=commit_id)

    peer_tips = list_ref_tips(peer_repo, target="main")
    drop_tip = next(t for t in peer_tips if t.source == "drop" and t.sender_id == "asgard")
    assert drop_tip.commit_id == commit_id
