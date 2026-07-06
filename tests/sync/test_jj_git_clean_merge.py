import pytest

from support.markers import requires_jj


@pytest.mark.integration
@requires_jj
@pytest.mark.xfail(reason="sync: jj-git clean merge not implemented yet (design.md §19.2)", strict=False)
def test_jj_git_clean_merge():
    """A clean jj integration syncs cleanly to a plain Git node via the drop branch."""
    raise NotImplementedError
