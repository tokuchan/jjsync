import pytest


@pytest.mark.unit
@pytest.mark.xfail(reason="integrate: candidate reduction to heads not implemented yet (design.md §12.3)", strict=False)
def test_reduce_to_heads_drops_ancestors():
    """A candidate tip that's an ancestor of another candidate is excluded from the antichain."""
    raise NotImplementedError
