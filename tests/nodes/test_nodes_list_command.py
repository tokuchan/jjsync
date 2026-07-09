from pathlib import Path

import pytest
from approvaltests import Options, verify
from approvaltests.scrubbers.scrubbers import create_regex_scrubber
from click.testing import CliRunner

from jjsync.cli import cli

_SCRUB_HASHES = Options().with_scrubber(create_regex_scrubber(r"[0-9a-f]{7,40}", lambda i: f"<sha:{i}>"))


@pytest.mark.approval
@pytest.mark.integration
def test_nodes_list_prints_the_configured_node_registry(git_repo: Path, monkeypatch: pytest.MonkeyPatch):
    (git_repo / ".jjsync.toml").write_text(
        "\n".join(
            [
                "[nodes.asgard]",
                'kind = "jj"',
                "conflict_capable = true",
                "trusted = true",
                "",
                "[nodes.nas]",
                'kind = "git"',
                "conflict_capable = false",
                "trusted = true",
                "",
            ]
        )
    )
    monkeypatch.chdir(git_repo)
    monkeypatch.setenv("COLUMNS", "100")

    result = CliRunner().invoke(cli, ["nodes", "list"])

    assert result.exit_code == 0, result.output
    verify(result.output, options=_SCRUB_HASHES)


@pytest.mark.integration
def test_nodes_list_without_config_is_a_clean_error(git_repo: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["nodes", "list"])

    assert result.exit_code != 0
    assert ".jjsync.toml" in result.output
