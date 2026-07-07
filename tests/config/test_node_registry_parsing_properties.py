import pytest
from hypothesis import given
from hypothesis import strategies as st

from jjsync.config import NODE_ID_PATTERN, parse_node_registry

# Excludes quote/backslash/newline/control chars, which would need TOML
# string escaping -- a TOML-parsing concern, not what this property tests.
_safe_chars = st.characters(
    blacklist_characters='"\\\n\r',
    blacklist_categories=("Cc", "Cs"),
    min_codepoint=32,
    max_codepoint=0x2FFF,
)


@pytest.mark.unit
@given(node_id=st.text(alphabet=_safe_chars, min_size=1, max_size=10))
def test_node_id_validity_matches_the_allowed_character_pattern(node_id: str) -> None:
    toml_text = f'[nodes."{node_id}"]\nkind = "git"\nconflict_capable = false\ntrusted = true\n'

    if NODE_ID_PATTERN.match(node_id):
        registry = parse_node_registry(toml_text)
        assert node_id in registry
    else:
        with pytest.raises(ValueError):
            parse_node_registry(toml_text)
