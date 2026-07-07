import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from jjsync.refs import decode_target, encode_target


@pytest.mark.unit
@example("a%2Fb")  # a target containing a literal "%2F" broke the round-trip
@given(st.text(min_size=1))
def test_target_round_trips_through_encoding(target: str) -> None:
    assert decode_target(encode_target(target)) == target
