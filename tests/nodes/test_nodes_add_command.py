from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.cli import cli
from jjsync.config import parse_node_registry


@pytest.mark.integration
def test_nodes_add_creates_a_new_entry_in_a_fresh_config(git_repo: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(
        cli, ["nodes", "add", "asgard", "--kind", "jj", "--conflict-capable", "--trusted"]
    )

    assert result.exit_code == 0, result.output
    registry = parse_node_registry((git_repo / ".jjsync.toml").read_text())
    assert registry["asgard"].kind == "jj"
    assert registry["asgard"].conflict_capable is True
    assert registry["asgard"].trusted is True


@pytest.mark.integration
def test_nodes_add_refuses_to_overwrite_an_existing_node(git_repo: Path, monkeypatch: pytest.MonkeyPatch):
    (git_repo / ".jjsync.toml").write_text(
        '[nodes.asgard]\nkind = "jj"\nconflict_capable = true\ntrusted = true\n'
    )
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["nodes", "add", "asgard", "--kind", "git"])

    assert result.exit_code != 0
    assert "asgard" in result.output
