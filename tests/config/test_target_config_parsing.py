import pytest

from jjsync.config import parse_target_config


@pytest.mark.unit
def test_parses_remotes_list_for_named_target():
    toml_text = """
[targets.main]
remotes = ["origin", "nas", "laptop"]
"""

    config = parse_target_config(toml_text, "main")

    assert config.remotes == ["origin", "nas", "laptop"]


@pytest.mark.unit
def test_missing_target_table_raises_clear_error():
    toml_text = """
[targets.main]
remotes = ["origin"]
"""

    with pytest.raises(ValueError, match="notes"):
        parse_target_config(toml_text, "notes")
