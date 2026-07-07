import pytest

from jjsync.config import parse_node_registry


@pytest.mark.unit
def test_corrupted_config_reports_a_clear_error_not_a_raw_parser_message():
    malformed = '[nodes.asgard\nkind = "jj"'

    with pytest.raises(ValueError, match=r"invalid \.jjsync\.toml"):
        parse_node_registry(malformed)
