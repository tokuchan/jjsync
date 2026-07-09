from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.cli import cli
from support.repo_builders import add_remote, commit_file, init_git_repo


@pytest.mark.integration
def test_fetch_command_fetches_every_configured_remote_without_integrating(
    git_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    peer1 = init_git_repo(tmp_path / "peer1")
    commit_file(peer1, "from-peer1.txt", "hi from peer1\n", "peer1 commit")
    add_remote(git_repo, "peer1", peer1)

    peer2 = init_git_repo(tmp_path / "peer2")
    commit_file(peer2, "from-peer2.txt", "hi from peer2\n", "peer2 commit")
    add_remote(git_repo, "peer2", peer2)

    (git_repo / ".jjsync.toml").write_text('[targets.main]\nremotes = ["peer1", "peer2"]\n')
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["fetch", "main"])

    assert result.exit_code == 0, result.output
    # fetch only updates remote-tracking refs -- the local working copy is
    # untouched (no integration happened).
    assert not (git_repo / "from-peer1.txt").exists()
    assert not (git_repo / "from-peer2.txt").exists()
    assert "peer1" in result.output
    assert "peer2" in result.output


@pytest.mark.integration
def test_fetch_command_without_remote_or_config_is_a_clean_error(
    git_repo: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["fetch", "main"])

    assert result.exit_code != 0
    assert "--remote" in result.output
