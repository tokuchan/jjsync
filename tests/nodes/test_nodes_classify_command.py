from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.cli import cli
from jjsync.config import parse_node_registry


@pytest.mark.integration
def test_nodes_classify_updates_kind_and_preserves_comments(git_repo: Path, monkeypatch: pytest.MonkeyPatch):
    (git_repo / ".jjsync.toml").write_text(
        "\n".join(
            [
                "# hand-written note about this node",
                "[nodes.asgard]",
                'kind = "unknown"',
                "conflict_capable = false",
                "trusted = true",
                "",
            ]
        )
    )
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["nodes", "classify", "asgard", "jj"])

    assert result.exit_code == 0, result.output
    config_text = (git_repo / ".jjsync.toml").read_text()
    assert "# hand-written note about this node" in config_text
    registry = parse_node_registry(config_text)
    assert registry["asgard"].kind == "jj"
    # unrelated fields are untouched by classify.
    assert registry["asgard"].trusted is True


@pytest.mark.integration
def test_nodes_classify_errors_cleanly_on_unknown_node(git_repo: Path, monkeypatch: pytest.MonkeyPatch):
    (git_repo / ".jjsync.toml").write_text(
        '[nodes.nas]\nkind = "git"\nconflict_capable = false\ntrusted = true\n'
    )
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["nodes", "classify", "asgard", "jj"])

    assert result.exit_code != 0
    assert "asgard" in result.output
