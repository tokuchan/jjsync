import pytest


@pytest.mark.unit
@pytest.mark.xfail(reason="config: .jjsync.toml node registry parsing not implemented yet (design.md §8)", strict=False)
def test_parses_node_kind_and_conflict_capability():
    """A [nodes.<id>] table parses kind/conflict_capable/trusted into NodeInfo."""
    raise NotImplementedError
