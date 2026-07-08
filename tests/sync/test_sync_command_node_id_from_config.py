from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.cli import cli
from support.repo_builders import add_remote, commit_file, init_git_repo, make_drop_branch


@pytest.mark.integration
def test_sync_reads_node_id_from_jjsync_toml_when_flag_omitted(
    git_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    peer_repo = init_git_repo(tmp_path / "peer")
    peer_commit = commit_file(peer_repo, "from-peer.txt", "hi\n", "peer commit")
    make_drop_branch(peer_repo, sender_id="laptop", encoded_target="main", ref=peer_commit)
    add_remote(git_repo, "peer", peer_repo)
    (git_repo / ".jjsync.toml").write_text('node_id = "asgard"\n')
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["sync", "main", "--remote", "peer"])

    assert result.exit_code == 0, result.output
    assert "synced/asgard/main" in result.output
