import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.cli import cli
from support.markers import requires_jj
from support.repo_builders import add_remote, init_jj_repo, jj_new_commit, make_drop_branch


@pytest.mark.integration
@requires_jj
def test_sync_command_jj_merges_drop_tips_from_all_configured_remotes_and_publishes_to_all(
    jj_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    peer1 = init_jj_repo(tmp_path / "peer1")
    peer1_commit = jj_new_commit(peer1, "main", "from-peer1.txt", "hi from peer1\n", "peer1 change")
    make_drop_branch(peer1, sender_id="laptop", encoded_target="main", ref=peer1_commit)
    add_remote(jj_repo, "peer1", peer1)

    peer2 = init_jj_repo(tmp_path / "peer2")
    peer2_commit = jj_new_commit(peer2, "main", "from-peer2.txt", "hi from peer2\n", "peer2 change")
    make_drop_branch(peer2, sender_id="nas", encoded_target="main", ref=peer2_commit)
    add_remote(jj_repo, "peer2", peer2)

    (jj_repo / ".jjsync.toml").write_text(
        'node_id = "asgard"\n[targets.main]\nremotes = ["peer1", "peer2"]\n'
    )
    monkeypatch.chdir(jj_repo)

    result = CliRunner().invoke(cli, ["sync", "main"])

    assert result.exit_code == 0, result.output
    assert (jj_repo / "from-peer1.txt").exists()
    assert (jj_repo / "from-peer2.txt").exists()

    for peer in (peer1, peer2):
        peer_refs = subprocess.run(
            ["git", "for-each-ref", "refs/heads/synced/"],
            cwd=peer,
            capture_output=True,
            text=True,
            check=True,
        )
        assert "asgard/main" in peer_refs.stdout
