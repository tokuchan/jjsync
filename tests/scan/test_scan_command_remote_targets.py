from pathlib import Path

import pytest
from approvaltests import Options, verify
from approvaltests.scrubbers.scrubbers import create_regex_scrubber
from click.testing import CliRunner

from jjsync.cli import cli
from support.repo_builders import add_remote, fetch, init_git_repo

_SCRUB_HASHES = Options().with_scrubber(create_regex_scrubber(r"[0-9a-f]{7,40}", lambda i: f"<sha:{i}>"))


@pytest.mark.approval
@pytest.mark.integration
def test_scan_command_shows_remote_target_status(
    git_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    remote_repo = init_git_repo(tmp_path / "remote")
    add_remote(git_repo, "origin", remote_repo)
    fetch(git_repo, "origin")
    monkeypatch.chdir(git_repo)
    monkeypatch.setenv("COLUMNS", "100")

    result = CliRunner().invoke(cli, ["scan", "main", "--node-id", "asgard"])

    assert result.exit_code == 0
    verify(result.output, options=_SCRUB_HASHES)
