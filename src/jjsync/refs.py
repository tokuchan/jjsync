"""Encoding of sync target names into drop-branch ref segments (design.md §9)."""


def encode_target(target: str) -> str:
    """Percent-encode a target name for embedding in a drop-branch ref.

    Drop branches are named ``refs/heads/synced/<sender-id>/<encoded-target>``
    (design.md §5.3). Since a target name may itself contain slashes (e.g.
    ``"project/foo"``), those slashes must be encoded first or they'd be
    indistinguishable from ref path separators.

    Args:
        target: The sync target name, e.g. ``"main"`` or ``"project/foo"``.

    Returns:
        The encoded name, safe to embed as a single ref path segment.

    Raises:
        ValueError: If `target` is empty.

    Example:
        >>> encode_target("main")
        'main'
        >>> encode_target("project/foo")
        'project%2Ffoo'
    """
    if not target:
        raise ValueError("target name must not be empty")
    return target.replace("/", "%2F")


def decode_target(encoded: str) -> str:
    """Reverse `encode_target`.

    Args:
        encoded: A target name as produced by `encode_target`.

    Returns:
        The original target name, slashes restored.

    Example:
        >>> decode_target("project%2Ffoo")
        'project/foo'
    """
    return encoded.replace("%2F", "/")
