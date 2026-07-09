from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.cli import cli
from support.markers import requires_jj
from support.repo_builders import add_remote, init_jj_repo, jj_advance_bookmark


@pytest.mark.integration
@requires_jj
def test_sync_jj_integrates_peer_direct_target_advance_even_without_a_drop_branch(
    jj_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    peer = init_jj_repo(tmp_path / "peer")
    jj_advance_bookmark(peer, "main", "from-peer.txt", "hi from peer\n", "peer change on main directly")
    add_remote(jj_repo, "peer", peer)
    (jj_repo / ".jjsync.toml").write_text('[targets.main]\nremotes = ["peer"]\n')
    monkeypatch.chdir(jj_repo)

    result = CliRunner().invoke(cli, ["sync", "main", "--node-id", "asgard"])

    assert result.exit_code == 0, result.output
    assert (jj_repo / "from-peer.txt").exists()
