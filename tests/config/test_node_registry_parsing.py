import pytest

from jjsync.config import parse_node_registry


@pytest.mark.unit
def test_parses_node_kind_and_conflict_capability():
    toml_text = """
    [nodes.asgard]
    kind = "jj"
    conflict_capable = true
    trusted = true

    [nodes.nas]
    kind = "git"
    conflict_capable = false
    trusted = true
    """

    registry = parse_node_registry(toml_text)

    assert registry["asgard"].node_id == "asgard"
    assert registry["asgard"].kind == "jj"
    assert registry["asgard"].conflict_capable is True
    assert registry["asgard"].trusted is True

    assert registry["nas"].kind == "git"
    assert registry["nas"].conflict_capable is False
