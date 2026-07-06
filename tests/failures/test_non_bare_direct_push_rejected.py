import pytest


@pytest.mark.integration
@pytest.mark.xfail(
    reason="failure: non-bare direct push rejection not implemented yet (design.md §19.3, §13.1)",
    strict=False,
)
def test_direct_push_rejection_is_not_fatal_if_drop_push_succeeded():
    """Pushing refs/heads/<target> to a non-bare checked-out remote fails without failing the sync."""
    raise NotImplementedError
