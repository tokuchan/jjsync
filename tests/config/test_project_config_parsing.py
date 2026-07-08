import pytest

from jjsync.config import parse_project_config


@pytest.mark.unit
def test_parses_node_id_from_top_level_config():
    toml_text = """
    node_id = "asgard"
    """

    config = parse_project_config(toml_text)

    assert config.node_id == "asgard"


@pytest.mark.unit
def test_missing_node_id_is_a_clear_error():
    with pytest.raises(ValueError, match="node_id"):
        parse_project_config("")
