from pathlib import Path
import pytest
from approvaltests import Options, verify
from approvaltests.scrubbers.scrubbers import create_regex_scrubber
from click.testing import CliRunner

from jjsync.cli import cli
from support.markers import requires_jj
from support.repo_builders import make_drop_branch

_SCRUB_HASHES = Options().with_scrubber(
    create_regex_scrubber(r"[0-9a-f]{7,40}", lambda i: f"<sha:{i}>")
)


@pytest.mark.approval
@pytest.mark.integration
@requires_jj
def test_scan_command_prints_local_and_drop_branch_tips(jj_repo: Path, monkeypatch: pytest.MonkeyPatch):
    # A colocated jj repo exports its bookmarks as real Git refs, so the same
    # `scan` command applies unchanged here.
    make_drop_branch(jj_repo, sender_id="laptop", encoded_target="main")
    monkeypatch.chdir(jj_repo)
    monkeypatch.setenv("COLUMNS", "100")

    result = CliRunner().invoke(cli, ["scan", "main", "--node-id", "asgard"])

    assert result.exit_code == 0
    verify(result.output, options=_SCRUB_HASHES)
