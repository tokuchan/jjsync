import pytest

from jjsync.config import parse_node_registry


@pytest.mark.unit
def test_node_id_with_a_slash_is_rejected():
    toml_text = """
    [nodes."laptop/2"]
    kind = "git"
    conflict_capable = false
    trusted = true
    """

    with pytest.raises(ValueError, match="laptop/2"):
        parse_node_registry(toml_text)
