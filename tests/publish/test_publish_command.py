from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.backend.git_backend import list_ref_tips
from jjsync.cli import cli
from support.repo_builders import add_remote, init_git_repo


@pytest.mark.integration
def test_publish_command_pushes_current_local_target_as_drop_branch(
    git_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    peer = init_git_repo(tmp_path / "peer")
    add_remote(git_repo, "peer", peer)
    (git_repo / ".jjsync.toml").write_text('[targets.main]\nremotes = ["peer"]\n')
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["publish", "main", "--node-id", "asgard"])

    assert result.exit_code == 0, result.output
    peer_tips = list_ref_tips(peer, target="main")
    published = next(t for t in peer_tips if t.source == "drop" and t.sender_id == "asgard")
    assert published is not None
