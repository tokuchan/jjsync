from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.backend.git_backend import list_ref_tips
from jjsync.cli import cli
from support.repo_builders import checkout, checkout_new_branch, commit_file, make_drop_branch


@pytest.mark.integration
def test_cleanup_dry_run_reports_but_does_not_delete_absorbed_drop_branch(
    git_repo: Path, monkeypatch: pytest.MonkeyPatch
):
    # The drop branch points at main's own current tip -- already fully
    # absorbed, the textbook "stale" case.
    make_drop_branch(git_repo, sender_id="laptop", encoded_target="main")
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["cleanup", "main"])

    assert result.exit_code == 0, result.output
    assert "synced/laptop/main" in result.output
    assert "--yes" in result.output
    tips = list_ref_tips(git_repo, target="main")
    assert any(t.source == "drop" and t.sender_id == "laptop" for t in tips)


@pytest.mark.integration
def test_cleanup_yes_deletes_absorbed_drop_branch(git_repo: Path, monkeypatch: pytest.MonkeyPatch):
    make_drop_branch(git_repo, sender_id="laptop", encoded_target="main")
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["cleanup", "main", "--yes"])

    assert result.exit_code == 0, result.output
    tips = list_ref_tips(git_repo, target="main")
    assert not any(t.source == "drop" and t.sender_id == "laptop" for t in tips)


@pytest.mark.integration
def test_cleanup_leaves_a_not_yet_absorbed_drop_branch_alone(git_repo: Path, monkeypatch: pytest.MonkeyPatch):
    # laptop's drop branch is ahead of main -- not absorbed, must survive
    # cleanup even with --yes.
    checkout_new_branch(git_repo, "temp")
    commit_file(git_repo, "from-laptop.txt", "new work\n", "laptop commit")
    make_drop_branch(git_repo, sender_id="laptop", encoded_target="main", ref="temp")
    checkout(git_repo, "main")
    monkeypatch.chdir(git_repo)

    result = CliRunner().invoke(cli, ["cleanup", "main", "--yes"])

    assert result.exit_code == 0, result.output
    tips = list_ref_tips(git_repo, target="main")
    assert any(t.source == "drop" and t.sender_id == "laptop" for t in tips)
