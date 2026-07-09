from pathlib import Path

import pytest
from click.testing import CliRunner

from jjsync.backend.git_backend import list_ref_tips
from jjsync.cli import cli
from support.repo_builders import add_remote, commit_file, init_git_repo, make_drop_branch


@pytest.mark.integration
def test_integrate_command_merges_but_does_not_publish(
    git_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    peer = init_git_repo(tmp_path / "peer")
    peer_commit = commit_file(peer, "from-peer.txt", "hi\n", "peer commit")
    make_drop_branch(peer, sender_id="laptop", encoded_target="main", ref=peer_commit)
    add_remote(git_repo, "peer", peer)
    (git_repo / ".jjsync.toml").write_text('[targets.main]\nremotes = ["peer"]\n')
    monkeypatch.chdir(git_repo)

    # design.md §11.3: integrate operates on already-fetched refs -- fetch
    # explicitly first, since integrate itself must not fetch.
    fetch_result = CliRunner().invoke(cli, ["fetch", "main"])
    assert fetch_result.exit_code == 0, fetch_result.output
    peer_refs_before = {t.name: t.commit_id for t in list_ref_tips(peer, target="main")}

    result = CliRunner().invoke(cli, ["integrate", "main"])

    assert result.exit_code == 0, result.output
    assert (git_repo / "from-peer.txt").exists()
    # nothing was pushed anywhere -- the peer's own refs are untouched.
    peer_refs_after = {t.name: t.commit_id for t in list_ref_tips(peer, target="main")}
    assert peer_refs_after == peer_refs_before
