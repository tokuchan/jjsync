import pytest

from jjsync.integrate import reduce_to_heads


@pytest.mark.unit
def test_reduce_to_heads_drops_ancestors():
    # "a" is an ancestor of "b"; "c" is unrelated to both.
    ancestor_pairs = {("a", "b")}

    def is_ancestor(candidate: str, other: str) -> bool:
        return (candidate, other) in ancestor_pairs

    result = reduce_to_heads(["a", "b", "c"], is_ancestor=is_ancestor)

    assert set(result) == {"b", "c"}
