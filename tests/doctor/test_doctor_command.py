import re
from pathlib import Path

import pytest
from approvaltests import Options, verify
from click.testing import CliRunner

from jjsync.cli import cli


def _scrub_doctor_output(text: str) -> str:
    # Whether `jj` happens to be on PATH is a property of the machine
    # running the suite, not of the repo under test -- scrub it so this
    # snapshot doesn't flip between machines that do/don't have jj
    # installed.
    return re.sub(r"jj binary\s+\S+\s+\S.*", "jj binary       <varies by machine>", text)


_SCRUB_DOCTOR = Options().with_scrubber(_scrub_doctor_output)


@pytest.mark.approval
@pytest.mark.integration
def test_doctor_reports_a_healthy_configured_repo(git_repo: Path, monkeypatch: pytest.MonkeyPatch):
    (git_repo / ".jjsync.toml").write_text(
        "\n".join(
            [
                'node_id = "asgard"',
                "",
                "[nodes.asgard]",
                'kind = "git"',
                "conflict_capable = false",
                "trusted = true",
                "",
            ]
        )
    )
    monkeypatch.chdir(git_repo)
    monkeypatch.setenv("COLUMNS", "100")

    result = CliRunner().invoke(cli, ["doctor"])

    assert result.exit_code == 0, result.output
    verify(result.output, options=_SCRUB_DOCTOR)


@pytest.mark.integration
def test_doctor_warns_but_does_not_fail_without_config(git_repo: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(git_repo)
    monkeypatch.setenv("COLUMNS", "100")

    result = CliRunner().invoke(cli, ["doctor"])

    assert result.exit_code == 0, result.output
    assert ".jjsync.toml" in result.output


@pytest.mark.integration
def test_doctor_fails_outside_a_git_repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("COLUMNS", "100")

    result = CliRunner().invoke(cli, ["doctor"])

    assert result.exit_code != 0
