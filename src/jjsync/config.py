import re
import tomllib
from dataclasses import dataclass
from typing import Literal

_NODE_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")


@dataclass(frozen=True)
class NodeInfo:
    node_id: str
    kind: Literal["jj", "git", "unknown"]
    conflict_capable: bool
    trusted: bool


def parse_node_registry(toml_text: str) -> dict[str, NodeInfo]:
    try:
        data = tomllib.loads(toml_text)
    except tomllib.TOMLDecodeError as e:
        raise ValueError(f"invalid .jjsync.toml: {e}") from e
    nodes = data.get("nodes", {})
    for node_id in nodes:
        if not _NODE_ID_RE.match(node_id):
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
