import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.cli import cli
from support.markers import requires_jj
from support.repo_builders import add_remote, init_jj_repo, jj_new_commit, make_drop_branch


@pytest.mark.integration
@requires_jj
def test_integrate_command_jj_merges_but_does_not_publish(
    jj_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    peer = init_jj_repo(tmp_path / "peer")
    peer_commit = jj_new_commit(peer, "main", "from-peer.txt", "hi\n", "peer change")
    make_drop_branch(peer, sender_id="laptop", encoded_target="main", ref=peer_commit)
    add_remote(jj_repo, "peer", peer)
    (jj_repo / ".jjsync.toml").write_text('[targets.main]\nremotes = ["peer"]\n')
    monkeypatch.chdir(jj_repo)

    fetch_result = CliRunner().invoke(cli, ["fetch", "main"])
    assert fetch_result.exit_code == 0, fetch_result.output

    result = CliRunner().invoke(cli, ["integrate", "main"])

    assert result.exit_code == 0, result.output
    assert (jj_repo / "from-peer.txt").exists()
    peer_refs = subprocess.run(
        ["git", "for-each-ref", "refs/heads/"], cwd=peer, capture_output=True, text=True, check=True
    )
    # the peer's own preexisting drop branch is untouched; nothing new is added.
    assert "asgard" not in peer_refs.stdout
