import pytest

from support.markers import requires_jj


@pytest.mark.integration
@requires_jj
@pytest.mark.xfail(
    reason="sync: jj-jj conflicted merge to a conflict-capable node not implemented yet (design.md §19.2, §14.2)",
    strict=False,
)
def test_jj_jj_conflicted_merge_publishes_to_conflict_capable_node():
    """A conflicted integration publishes under jj-conflicts/ only to a conflict-capable jj node."""
    raise NotImplementedError
