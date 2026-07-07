from pathlib import Path
import subprocess

import pytest

from jjsync.backend.jj_backend import integrate, publish_conflicted
from support.markers import requires_jj
from support.repo_builders import add_remote, init_jj_repo, jj_advance_bookmark, jj_commit_id, jj_new_commit


@pytest.mark.integration
@requires_jj
def test_jj_jj_conflicted_merge_publishes_to_conflict_capable_node(jj_repo: Path, tmp_path: Path):
    peer_repo = init_jj_repo(tmp_path / "peer")
    add_remote(jj_repo, "peer", peer_repo)

    base = jj_commit_id(jj_repo, "main")
    jj_advance_bookmark(jj_repo, "main", "README.md", "main version\n", "main change")
    other_commit = jj_new_commit(jj_repo, base, "README.md", "other version\n", "other change")

    commit_id, conflicted = integrate(jj_repo, target="main", candidate_revisions=["main", other_commit])
    assert conflicted is True

    publish_conflicted(jj_repo, remote="peer", node_id="asgard", target="main", commit=commit_id)

    result = subprocess.run(
        ["git", "for-each-ref", "refs/heads/jj-conflicts/"],
        cwd=peer_repo,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "jj-conflicts/asgard/main" in result.stdout
