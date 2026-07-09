from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.cli import cli
from support.repo_builders import add_remote, commit_file, init_git_repo


@pytest.mark.integration
def test_sync_integrates_peer_direct_target_advance_even_without_a_drop_branch(
    git_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    # design.md §12.2 step 6 / §13.1 step 6: remote target bookmarks are a
    # candidate source in their own right, distinct from drop tips -- a peer
    # that advances `main` directly (no synced/* drop branch at all) must
    # still be integrated, not silently dropped.
    peer = init_git_repo(tmp_path / "peer")
    commit_file(peer, "from-peer.txt", "hi from peer\n", "peer commit on main directly")
    add_remote(git_repo, "peer", peer)
    (git_repo / ".jjsync.toml").write_text('[targets.main]\nremotes = ["peer"]\n')
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["sync", "main", "--node-id", "asgard"])

    assert result.exit_code == 0, result.output
    assert (git_repo / "from-peer.txt").exists()
