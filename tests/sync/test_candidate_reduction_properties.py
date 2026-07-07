import pytest
from hypothesis import given
from hypothesis import strategies as st

from jjsync.integrate import reduce_to_heads

_LABELS = st.integers(min_value=0, max_value=10).map(str)


@pytest.mark.unit
@given(candidates=st.lists(_LABELS, unique=True, min_size=1, max_size=8), data=st.data())
def test_reduce_to_heads_result_is_a_subset_and_antichain(
    candidates: list[str], data: st.DataObject
) -> None:
    # An arbitrary (not necessarily transitive/acyclic) ancestor relation --
    # reduce_to_heads's contract doesn't assume one, so neither does this test.
    ancestry: set[tuple[str, str]] = data.draw(
        st.sets(
            st.tuples(st.sampled_from(candidates), st.sampled_from(candidates)).filter(
                lambda pair: pair[0] != pair[1]
            )
        )
    )

    def is_ancestor(a: str, b: str) -> bool:
        return (a, b) in ancestry

    result = reduce_to_heads(candidates, is_ancestor=is_ancestor)

    assert set(result) <= set(candidates)
    assert all(not is_ancestor(x, y) for x in result for y in result if x != y)
