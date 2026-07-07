from pathlib import Path

import pytest

from jjsync.backend.jj_backend import fast_forward
from support.markers import requires_jj
from support.repo_builders import jj_commit_id, jj_new_commit


@pytest.mark.integration
@requires_jj
def test_fast_forward_moves_the_bookmark_without_a_merge_commit(jj_repo: Path):
    ahead_commit = jj_new_commit(jj_repo, "main", "ahead.txt", "ahead\n", "ahead change")

    fast_forward(jj_repo, "main", ahead_commit)

    assert jj_commit_id(jj_repo, "main") == ahead_commit
