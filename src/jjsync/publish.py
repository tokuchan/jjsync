from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class PublishDestination:
    remote: str
    node_id: str | None
    node_kind: Literal["jj", "git", "unknown"]
    conflict_capable: bool = False


@dataclass(frozen=True)
class PublishPlan:
    clean_drop_refs: tuple[str, ...]
    conflict_drop_refs: tuple[str, ...]
    blocked: tuple[str, ...]


def build_publish_plan(destinations: list[PublishDestination], *, conflicted: bool) -> PublishPlan:
    clean_drop_refs: list[str] = []
    conflict_drop_refs: list[str] = []
    blocked: list[str] = []
    for dest in destinations:
        if not conflicted:
            clean_drop_refs.append(dest.remote)
        elif dest.node_kind == "jj" and dest.conflict_capable:
            conflict_drop_refs.append(dest.remote)
        else:
            blocked.append(dest.remote)
    return PublishPlan(
        clean_drop_refs=tuple(clean_drop_refs),
        conflict_drop_refs=tuple(conflict_drop_refs),
        blocked=tuple(blocked),
    )
