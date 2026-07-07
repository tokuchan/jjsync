from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.cli import cli
from support.markers import requires_jj
from support.repo_builders import add_remote, init_git_repo, init_jj_repo


@pytest.mark.integration
def test_sync_git_reports_a_clean_error_when_target_does_not_exist(
    git_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    peer_repo = init_git_repo(tmp_path / "peer")
    add_remote(git_repo, "peer", peer_repo)
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["sync", "no-such-target", "--node-id", "asgard", "--remote", "peer"])

    assert result.exit_code != 0
    assert "no local" in str(result.output).lower() or "no local" in str(result.exception)


@pytest.mark.integration
@requires_jj
def test_sync_jj_reports_a_clean_error_when_target_does_not_exist(
    jj_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    peer_repo = init_jj_repo(tmp_path / "peer")
    add_remote(jj_repo, "peer", peer_repo)
    monkeypatch.chdir(jj_repo)

    result = CliRunner().invoke(cli, ["sync", "no-such-target", "--node-id", "asgard", "--remote", "peer"])

    assert result.exit_code != 0
    assert "no local" in str(result.output).lower() or "no local" in str(result.exception)
