"""Node registry parsing from .jjsync.toml (design.md §8, §8.1).

`NodeInfo` is a pydantic model, not a plain dataclass, because it's parsed
from untrusted external input (the config file) — see ADR 0004 for the
pydantic/dataclass boundary rule this follows.
"""

import re
import tomllib
from typing import Literal

from pydantic import BaseModel, ConfigDict

#: A valid node id (design.md §5.1): no slashes, matches this in full.
NODE_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]+$")


class NodeInfo(BaseModel):
    """One node's registry entry, parsed from a ``[nodes.<id>]`` table.

    Strict field types: a config author writing ``conflict_capable = "yes"``
    (a string, not TOML's native unquoted boolean) gets a validation error,
    not a silently-accepted wrong-typed value — pydantic's default "lax"
    coercion would accept `"yes"`/`"false"` as boolean-ish strings, which
    would still leave a quoted `"false"` silently coerced away from
    surfacing the config author's mistake. Since TOML already has real
    booleans, there's no legitimate reason to accept a string here.

    Attributes:
        node_id: The node's id (the TOML table key), matching
            ``[A-Za-z0-9._-]+`` (design.md §5.1).
        kind: The node's backend kind.
        conflict_capable: Whether this node may receive unresolved jj
            conflict commits (design.md §5.5).
        trusted: Whether this node may influence direct target movement
            (design.md §8.1).
    """

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    node_id: str
    kind: Literal["jj", "git", "unknown"]
    conflict_capable: bool
    trusted: bool


def parse_node_registry(toml_text: str) -> dict[str, NodeInfo]:
    """Parse the ``[nodes.*]`` tables of a ``.jjsync.toml`` document.

    Args:
        toml_text: The config file contents (or any TOML document
            containing ``[nodes.<id>]`` tables in the same shape).

    Returns:
        A dict mapping each node id to its `NodeInfo`.

    Raises:
        ValueError: If `toml_text` isn't valid TOML, if a node id contains
            a character outside ``[A-Za-z0-9._-]`` (design.md §5.1 — node
            ids must not contain slashes), or if a node's fields don't
            match `NodeInfo`'s types (pydantic's `ValidationError` is a
            `ValueError` subclass).

    Example:
        >>> registry = parse_node_registry('''
        ... [nodes.asgard]
        ... kind = "jj"
        ... conflict_capable = true
        ... trusted = true
        ... ''')
        >>> registry["asgard"].kind
        'jj'
    """
    try:
        data = tomllib.loads(toml_text)
    except tomllib.TOMLDecodeError as e:
        raise ValueError(f"invalid .jjsync.toml: {e}") from e
    nodes = data.get("nodes", {})
    for node_id in nodes:
        if not NODE_ID_PATTERN.match(node_id):
            raise ValueError(
                f"invalid node id {node_id!r}: must match [A-Za-z0-9._-]+ (no slashes)"
            )
    return {
        node_id: NodeInfo(
            node_id=node_id,
            kind=fields["kind"],
            conflict_capable=fields["conflict_capable"],
            trusted=fields["trusted"],
        )
        for node_id, fields in nodes.items()
    }
