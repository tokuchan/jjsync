from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.backend.jj_backend import integrate, is_conflicted
from jjsync.cli import cli
from support.markers import requires_jj
from support.repo_builders import jj_advance_bookmark, jj_commit_id, jj_new_commit


@pytest.mark.integration
@requires_jj
def test_resolve_command_resolves_conflicted_target_with_a_given_tool(
    jj_repo: Path, monkeypatch: pytest.MonkeyPatch
):
    base = jj_commit_id(jj_repo, "main")
    jj_advance_bookmark(jj_repo, "main", "README.md", "version a\n", "change a")
    other = jj_new_commit(jj_repo, base, "README.md", "version b\n", "change b")
    _, conflicted = integrate(jj_repo, target="main", candidate_revisions=["main", other])
    assert conflicted is True
    monkeypatch.chdir(jj_repo)

    # `:ours` is one of jj's built-in merge tools (no external config or
    # scripting needed) -- picks side #1 of the conflict. A real jj
    # subprocess, not a mock (ADR 0002).
    result = CliRunner().invoke(cli, ["resolve", "main", "--tool", ":ours"])

    assert result.exit_code == 0, result.output
    assert not is_conflicted(jj_repo, "main")
    assert (jj_repo / "README.md").read_text() == "version a\n"
