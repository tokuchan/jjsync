from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.cli import cli


@pytest.mark.integration
def test_scan_reads_node_id_from_jjsync_toml_when_flag_omitted(
    git_repo: Path, monkeypatch: pytest.MonkeyPatch
):
    (git_repo / ".jjsync.toml").write_text('node_id = "asgard"\n')
    monkeypatch.chdir(git_repo)
    monkeypatch.setenv("COLUMNS", "100")

    result = CliRunner().invoke(cli, ["scan", "main"])

    assert result.exit_code == 0, result.output
    assert "Node:   asgard" in result.output


@pytest.mark.integration
def test_scan_without_node_id_or_config_is_a_clean_error(git_repo: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["scan", "main"])

    assert result.exit_code != 0
    assert "--node-id" in result.output
