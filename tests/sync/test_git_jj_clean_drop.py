import pytest

from support.markers import requires_jj


@pytest.mark.integration
@requires_jj
@pytest.mark.xfail(reason="sync: git-jj clean drop integration not implemented yet (design.md §19.2)", strict=False)
def test_git_jj_clean_drop_integration():
    """A Git node's drop branch is picked up and integrated cleanly by a jj node."""
    raise NotImplementedError
