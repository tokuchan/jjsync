import pytest

from jjsync.refs import decode_target, encode_target


@pytest.mark.unit
@pytest.mark.parametrize(
    ("target", "encoded"),
    [
        ("main", "main"),
        ("project/foo", "project%2Ffoo"),
        ("release/2026-q3", "release%2F2026-q3"),
    ],
)
def test_target_round_trips_through_encoding(target: str, encoded: str):
    assert encode_target(target) == encoded
    assert decode_target(encoded) == target
