from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.backend.git_backend import list_ref_tips
from jjsync.cli import cli
from support.repo_builders import add_remote, commit_file, init_git_repo, make_drop_branch


@pytest.mark.integration
def test_sync_command_integrates_and_publishes_peer_drop_branch(
    git_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    peer_repo = init_git_repo(tmp_path / "peer")
    peer_commit = commit_file(peer_repo, "from-peer.txt", "hi\n", "peer commit")
    make_drop_branch(peer_repo, sender_id="laptop", encoded_target="main", ref=peer_commit)
    add_remote(git_repo, "peer", peer_repo)
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["sync", "main", "--node-id", "asgard", "--remote", "peer"])

    assert result.exit_code == 0, result.output
    assert (git_repo / "from-peer.txt").exists()
    peer_tips = list_ref_tips(peer_repo, target="main")
    published = next(t for t in peer_tips if t.source == "drop" and t.sender_id == "asgard")
    assert published is not None
