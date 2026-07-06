import pytest

from support.markers import requires_jj


@pytest.mark.integration
@requires_jj
@pytest.mark.xfail(reason="sync: jj-jj clean merge not implemented yet (design.md §19.2)", strict=False)
def test_jj_jj_clean_merge():
    """Two jj nodes with non-conflicting heads converge to one clean integration revision."""
    raise NotImplementedError
