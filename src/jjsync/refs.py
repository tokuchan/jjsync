"""Encoding of sync target names into drop-branch ref segments (design.md §9)."""

from urllib.parse import quote, unquote


def encode_target(target: str) -> str:
    """Percent-encode a target name for embedding in a drop-branch ref.

    Drop branches are named ``refs/heads/synced/<sender-id>/<encoded-target>``
    (design.md §5.3). Since a target name may itself contain slashes (e.g.
    ``"project/foo"``), those slashes must be encoded first or they'd be
    indistinguishable from ref path separators.

    Uses standard percent-encoding (`urllib.parse.quote` with no safe
    characters) rather than a hand-rolled ``"/" -> "%2F"`` substitution: the
    hand-rolled version wasn't actually invertible for a target containing
    the literal substring ``"%2F"`` (a hypothesis round-trip property test
    found `decode_target(encode_target("a%2Fb"))` returned ``"a/b"``, not
    ``"a%2Fb"``, since it also unescaped the pre-existing ``"%2F"``).
    Percent-encoding the ``%`` character itself, not just ``/``, makes the
    round-trip hold for every input.

    Args:
        target: The sync target name, e.g. ``"main"`` or ``"project/foo"``.

    Returns:
        The encoded name, safe to embed as a single ref path segment.

    Raises:
        ValueError: If `target` is empty.

    Postconditions:
        ``decode_target(encode_target(target)) == target`` for every
        non-empty `target` (verified by
        `tests/refs/test_target_encoding_properties.py`).

    Example:
        >>> encode_target("main")
        'main'
        >>> encode_target("project/foo")
        'project%2Ffoo'
    """
    if not target:
        raise ValueError("target name must not be empty")
    return quote(target, safe="")


def decode_target(encoded: str) -> str:
    """Reverse `encode_target`.

    Args:
        encoded: A target name as produced by `encode_target`.

    Returns:
        The original target name, percent-encoding undone.

    Example:
        >>> decode_target("project%2Ffoo")
        'project/foo'
    """
    return unquote(encoded)
