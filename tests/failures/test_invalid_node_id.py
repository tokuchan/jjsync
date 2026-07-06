import pytest


@pytest.mark.unit
@pytest.mark.xfail(reason="failure: node id validation not implemented yet (design.md §5.1, §19.3)", strict=False)
def test_node_id_with_a_slash_is_rejected():
    """A node id must match [A-Za-z0-9._-]+ and must not contain a slash."""
    raise NotImplementedError
