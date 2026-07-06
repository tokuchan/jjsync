import pytest

from support.markers import requires_jj


@pytest.mark.integration
@requires_jj
@pytest.mark.xfail(
    reason="sync: conflicted jj integration must not reach a Git node (design.md §19.2, §4.3, §14.2)",
    strict=False,
)
def test_jj_git_conflicted_integration_is_blocked():
    """A conflicted jj integration is never published to a pure-Git node under any policy."""
    raise NotImplementedError
