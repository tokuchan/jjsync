import tomllib
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class NodeInfo:
    node_id: str
    kind: Literal["jj", "git", "unknown"]
    conflict_capable: bool
    trusted: bool


def parse_node_registry(toml_text: str) -> dict[str, NodeInfo]:
    data = tomllib.loads(toml_text)
    nodes = data.get("nodes", {})
    return {
        node_id: NodeInfo(
            node_id=node_id,
            kind=fields["kind"],
            conflict_capable=fields["conflict_capable"],
            trusted=fields["trusted"],
        )
        for node_id, fields in nodes.items()
    }
