from pathlib import Path

import pytest

from jjsync.backend.git_backend import list_ref_tips, publish
from support.repo_builders import add_remote, commit_file, init_git_repo


@pytest.mark.integration
def test_direct_push_rejection_is_not_fatal_if_drop_push_succeeded(git_repo: Path, tmp_path: Path):
    # A non-bare remote with "main" checked out rejects a direct push to it
    # (git's receive.denyCurrentBranch=refuse default) — the drop branch push
    # is unaffected since it's a different ref.
    remote_repo = init_git_repo(tmp_path / "remote")
    add_remote(git_repo, "origin", remote_repo)
    # init_git_repo() fixtures are fully frozen (identity/dates/content), so
    # a fresh remote_repo's HEAD is byte-identical to git_repo's HEAD unless
    # one of them moves — make a real, distinct commit to push.
    local_commit = commit_file(git_repo, "local-only.txt", "from local\n", "local commit")

    result = publish(git_repo, remote="origin", node_id="asgard", target="main", commit=local_commit)

    assert result.direct_push_rejected is True
    remote_tips = list_ref_tips(remote_repo, target="main")
    drop_tip = next(t for t in remote_tips if t.source == "drop")
    assert drop_tip.sender_id == "asgard"
    assert drop_tip.commit_id == local_commit
