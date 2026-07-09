import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.backend.jj_backend import integrate
from jjsync.cli import cli
from support.markers import requires_jj
from support.repo_builders import (
    add_remote,
    init_jj_repo,
    jj_advance_bookmark,
    jj_commit_id,
    jj_new_commit,
)


@pytest.mark.integration
@requires_jj
def test_publish_command_jj_clean_target(jj_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    peer = init_jj_repo(tmp_path / "peer")
    add_remote(jj_repo, "peer", peer)
    jj_advance_bookmark(jj_repo, "main", "local.txt", "local change\n", "local change")
    (jj_repo / ".jjsync.toml").write_text('[targets.main]\nremotes = ["peer"]\n')
    monkeypatch.chdir(jj_repo)

    result = CliRunner().invoke(cli, ["publish", "main", "--node-id", "asgard"])

    assert result.exit_code == 0, result.output
    peer_refs = subprocess.run(
        ["git", "for-each-ref", "refs/heads/synced/"],
        cwd=peer,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "asgard/main" in peer_refs.stdout


@pytest.mark.integration
@requires_jj
def test_publish_command_jj_conflicted_target_only_reaches_conflict_capable_peer(
    jj_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    # Build a genuinely conflicted local target bookmark directly (not via
    # `jjsync integrate`) -- publish must detect the conflict itself, from
    # whatever `target` already points to, not rely on having produced it.
    base = jj_commit_id(jj_repo, "main")
    jj_advance_bookmark(jj_repo, "main", "README.md", "version a\n", "change a")
    other = jj_new_commit(jj_repo, base, "README.md", "version b\n", "change b")
    _, conflicted = integrate(jj_repo, target="main", candidate_revisions=["main", other])
    assert conflicted is True

    not_capable = init_jj_repo(tmp_path / "not-capable")
    add_remote(jj_repo, "not-capable", not_capable)
    (jj_repo / ".jjsync.toml").write_text('[targets.main]\nremotes = ["not-capable"]\n')
    monkeypatch.chdir(jj_repo)

    # Without --conflict-capable: the peer must not receive the conflict.
    result = CliRunner().invoke(cli, ["publish", "main", "--node-id", "asgard"])

    assert result.exit_code == 0, result.output
    peer_refs = subprocess.run(
        ["git", "for-each-ref", "refs/heads/"], cwd=not_capable, capture_output=True, text=True, check=True
    )
    assert "asgard" not in peer_refs.stdout

    # With --conflict-capable: the peer receives it under jj-conflicts/.
    result = CliRunner().invoke(cli, ["publish", "main", "--node-id", "asgard", "--conflict-capable"])

    assert result.exit_code == 0, result.output
    peer_refs = subprocess.run(
        ["git", "for-each-ref", "refs/heads/jj-conflicts/"],
        cwd=not_capable,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "jj-conflicts/asgard/main" in peer_refs.stdout
