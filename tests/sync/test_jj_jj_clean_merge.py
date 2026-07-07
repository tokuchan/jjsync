from pathlib import Path

import pytest

from jjsync.backend.jj_backend import integrate
from support.markers import requires_jj
from support.repo_builders import jj_commit_id, jj_new_commit


@pytest.mark.integration
@requires_jj
def test_jj_integrate_merges_non_conflicting_revisions_cleanly(jj_repo: Path):
    # jj_repo's "main" bookmark already has one commit (the repo's initial
    # commit). Diverge from it, then merge both lines back together.
    other_commit = jj_new_commit(jj_repo, "main-", "other.txt", "from other\n", "other change")

    commit_id, conflicted = integrate(jj_repo, target="main", candidate_revisions=["main", other_commit])

    assert conflicted is False
    assert (jj_repo / "other.txt").exists()
    assert commit_id != ""
    # postcondition: `target` bookmark itself now points at the returned commit
    assert jj_commit_id(jj_repo, "main") == commit_id
