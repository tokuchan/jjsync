import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.cli import cli
from support.markers import requires_jj
from support.repo_builders import (
    add_remote,
    commit_file,
    init_git_repo,
    init_jj_repo,
    jj_advance_bookmark,
    jj_new_commit,
    make_drop_branch,
)


@pytest.mark.integration
@requires_jj
def test_sync_command_jj_clean_merge(jj_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    peer_repo = init_jj_repo(tmp_path / "peer")
    peer_commit = jj_new_commit(peer_repo, "main", "from-peer.txt", "hi\n", "peer change")
    make_drop_branch(peer_repo, sender_id="laptop", encoded_target="main", ref=peer_commit)
    add_remote(jj_repo, "peer", peer_repo)
    monkeypatch.chdir(jj_repo)

    result = CliRunner().invoke(cli, ["sync", "main", "--node-id", "asgard", "--remote", "peer"])

    assert result.exit_code == 0, result.output
    assert (jj_repo / "from-peer.txt").exists()
    peer_refs = subprocess.run(
        ["git", "for-each-ref", "refs/heads/synced/"],
        cwd=peer_repo,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "asgard/main" in peer_refs.stdout


@pytest.mark.integration
@requires_jj
def test_sync_command_jj_conflict_blocks_git_peer(
    jj_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    # Plain Git peer: NOT conflict-capable. It publishes a drop branch that
    # conflicts with a local change, so the sync must integrate locally but
    # refuse to publish anything back — the peer must never see the conflict.
    peer_repo = init_git_repo(tmp_path / "peer")
    peer_commit = commit_file(peer_repo, "README.md", "peer version\n", "peer change")
    make_drop_branch(peer_repo, sender_id="laptop", encoded_target="main", ref=peer_commit)
    add_remote(jj_repo, "peer", peer_repo)
    jj_advance_bookmark(jj_repo, "main", "README.md", "local version\n", "local change")
    monkeypatch.chdir(jj_repo)

    result = CliRunner().invoke(cli, ["sync", "main", "--node-id", "asgard", "--remote", "peer"])

    assert result.exit_code == 0, result.output
    peer_refs = subprocess.run(
        ["git", "for-each-ref", "refs/heads/"], cwd=peer_repo, capture_output=True, text=True, check=True
    )
    assert "asgard" not in peer_refs.stdout
