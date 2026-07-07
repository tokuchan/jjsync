from pathlib import Path
import subprocess

import pytest

from jjsync.backend.jj_backend import integrate
from jjsync.publish import PublishDestination, build_publish_plan
from support.markers import requires_jj
from support.repo_builders import add_remote, init_git_repo, jj_advance_bookmark, jj_commit_id, jj_new_commit


@pytest.mark.integration
@requires_jj
def test_jj_git_conflicted_integration_is_blocked(jj_repo: Path, tmp_path: Path):
    peer_repo = init_git_repo(tmp_path / "peer")
    add_remote(jj_repo, "peer", peer_repo)

    base = jj_commit_id(jj_repo, "main")
    jj_advance_bookmark(jj_repo, "main", "README.md", "main version\n", "main change")
    other_commit = jj_new_commit(jj_repo, base, "README.md", "other version\n", "other change")
    _commit_id, conflicted = integrate(jj_repo, target="main", candidate_revisions=["main", other_commit])
    assert conflicted is True

    peer_dest = PublishDestination(remote="peer", node_id="peer", node_kind="git")
    plan = build_publish_plan([peer_dest], conflicted=conflicted)

    assert peer_dest.remote in plan.blocked
    assert peer_dest.remote not in plan.clean_drop_refs
    assert peer_dest.remote not in plan.conflict_drop_refs
    # nothing was actually pushed: the peer never receives a drop branch
    result = subprocess.run(
        ["git", "for-each-ref", "refs/heads/synced/"],
        cwd=peer_repo,
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout == ""
