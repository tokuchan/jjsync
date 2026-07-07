from pathlib import Path

import pytest

from jjsync.backend.jj_backend import integrate
from support.markers import requires_jj
from support.repo_builders import jj_advance_bookmark, jj_commit_id, jj_new_commit


@pytest.mark.integration
@requires_jj
def test_integrate_refuses_to_move_the_bookmark_backwards_if_local_tip_is_omitted(jj_repo: Path):
    # Unlike git_backend.integrate (which `git checkout`s the target first,
    # implicitly including it), jj_backend.integrate only merges exactly
    # what it's given. Audited discovery: this does NOT silently drop local
    # progress as originally documented -- jj's own bookmark-safety check
    # refuses to move `target` backwards/sideways, raising instead. The
    # docstring was corrected to match this (safer) real behavior.
    base = jj_commit_id(jj_repo, "main")
    jj_advance_bookmark(jj_repo, "main", "local-only.txt", "local\n", "local change")
    other_commit = jj_new_commit(jj_repo, base, "other.txt", "other\n", "other change")

    with pytest.raises(RuntimeError, match="backwards or sideways"):
        integrate(jj_repo, target="main", candidate_revisions=[other_commit])
