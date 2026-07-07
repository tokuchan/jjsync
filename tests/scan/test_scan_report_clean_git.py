from pathlib import Path
import pytest
from approvaltests import Options, verify
from approvaltests.scrubbers.scrubbers import create_regex_scrubber
from click.testing import CliRunner

from jjsync.cli import cli
from support.repo_builders import make_drop_branch

_SCRUB_HASHES = Options().with_scrubber(
    create_regex_scrubber(r"[0-9a-f]{7,40}", lambda i: f"<sha:{i}>")
)


@pytest.mark.approval
@pytest.mark.integration
def test_scan_command_prints_local_and_drop_branch_tips(git_repo: Path, monkeypatch: pytest.MonkeyPatch):
    make_drop_branch(git_repo, sender_id="laptop", encoded_target="main")
    monkeypatch.chdir(git_repo)
    monkeypatch.setenv("COLUMNS", "100")

    result = CliRunner().invoke(cli, ["scan", "main", "--node-id", "asgard"])

    assert result.exit_code == 0
    verify(result.output, options=_SCRUB_HASHES)
