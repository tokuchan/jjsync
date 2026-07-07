import pytest

from jjsync.config import parse_node_registry


@pytest.mark.unit
def test_conflict_capable_as_a_string_is_rejected_not_silently_accepted():
    # design.md §14.2's safety guarantee depends on conflict_capable being a
    # real bool -- see ADR 0004: this was a live bug (a plain dataclass
    # silently accepted conflict_capable = "yes" as a string).
    toml_text = """
    [nodes.nas]
    kind = "git"
    conflict_capable = "yes"
    trusted = true
    """

    with pytest.raises(ValueError):
        parse_node_registry(toml_text)


@pytest.mark.unit
def test_conflict_capable_as_the_string_false_is_rejected_not_silently_truthy():
    # The dangerous case: a quoted "false" (easy TOML mistake, since the
    # real boolean is unquoted) must not be silently treated as truthy.
    toml_text = """
    [nodes.nas]
    kind = "git"
    conflict_capable = "false"
    trusted = true
    """

    with pytest.raises(ValueError):
        parse_node_registry(toml_text)
