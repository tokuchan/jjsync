from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.backend.git_backend import list_ref_tips
from jjsync.cli import cli
from support.repo_builders import add_remote, commit_file, init_git_repo, make_drop_branch


@pytest.mark.integration
def test_sync_command_merges_drop_tips_from_all_configured_remotes_and_publishes_to_all(
    git_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    peer1 = init_git_repo(tmp_path / "peer1")
    peer1_commit = commit_file(peer1, "from-peer1.txt", "hi from peer1\n", "peer1 commit")
    make_drop_branch(peer1, sender_id="laptop", encoded_target="main", ref=peer1_commit)
    add_remote(git_repo, "peer1", peer1)

    peer2 = init_git_repo(tmp_path / "peer2")
    peer2_commit = commit_file(peer2, "from-peer2.txt", "hi from peer2\n", "peer2 commit")
    make_drop_branch(peer2, sender_id="nas", encoded_target="main", ref=peer2_commit)
    add_remote(git_repo, "peer2", peer2)

    (git_repo / ".jjsync.toml").write_text('[targets.main]\nremotes = ["peer1", "peer2"]\n')
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["sync", "main", "--node-id", "asgard"])

    assert result.exit_code == 0, result.output
    assert (git_repo / "from-peer1.txt").exists()
    assert (git_repo / "from-peer2.txt").exists()

    for peer in (peer1, peer2):
        peer_tips = list_ref_tips(peer, target="main")
        published = next(t for t in peer_tips if t.source == "drop" and t.sender_id == "asgard")
        assert published is not None
