import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.cli import cli
from support.markers import requires_jj
from support.repo_builders import make_drop_branch


@pytest.mark.integration
@requires_jj
def test_cleanup_yes_deletes_absorbed_drop_bookmark_and_it_stays_deleted(
    jj_repo: Path, monkeypatch: pytest.MonkeyPatch
):
    make_drop_branch(jj_repo, sender_id="laptop", encoded_target="main")
    monkeypatch.chdir(jj_repo)

    result = CliRunner().invoke(cli, ["cleanup", "main", "--yes"])
    assert result.exit_code == 0, result.output

    # Deleting via git plumbing must not just remove the git ref -- jj must
    # actually drop the bookmark from its own view, and it must stay gone
    # after a subsequent jj command re-imports from the underlying git repo
    # (not silently resurrected).
    bookmarks_after_delete = subprocess.run(
        ["jj", "--config", "user.name=Test", "--config", "user.email=test@example.com", "bookmark", "list"],
        cwd=jj_repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "synced/laptop/main" not in bookmarks_after_delete

    subprocess.run(["jj", "st"], cwd=jj_repo, capture_output=True, text=True, check=True)

    bookmarks_after_jj_command = subprocess.run(
        ["jj", "--config", "user.name=Test", "--config", "user.email=test@example.com", "bookmark", "list"],
        cwd=jj_repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "synced/laptop/main" not in bookmarks_after_jj_command
