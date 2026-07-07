import pytest

from jjsync.refs import encode_target


@pytest.mark.unit
def test_empty_target_name_is_rejected():
    with pytest.raises(ValueError, match="target name"):
        encode_target("")
