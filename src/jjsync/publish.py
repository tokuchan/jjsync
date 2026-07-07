"""Publish-plan generation: which destinations get which ref (design.md §14, §18.4)."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class PublishDestination:
    """One candidate destination for a publish operation.

    Attributes:
        remote: The remote name to publish to.
        node_id: The destination node's id, if known; `None` for an
            unclassified/unknown sender (design.md §14.3).
        node_kind: The destination's backend kind.
        conflict_capable: Whether this node may receive unresolved jj
            conflict commits (design.md §5.5). Defaults to `False` — a
            destination is never treated as conflict-capable unless
            explicitly marked so.
    """

    remote: str
    node_id: str | None
    node_kind: Literal["jj", "git", "unknown"]
    conflict_capable: bool = False


@dataclass(frozen=True)
class PublishPlan:
    """The result of routing a set of destinations for one publish operation.

    Attributes:
        clean_drop_refs: Remotes to receive the clean (non-conflicted)
            drop branch.
        conflict_drop_refs: Remotes to receive the conflicted drop branch
            under the ``jj-conflicts/`` namespace (design.md §9.3).
        blocked: Remotes that receive nothing this round — either because
            the integration is conflicted and this destination isn't
            conflict-capable, or (future) because of an explicit policy.
    """

    clean_drop_refs: tuple[str, ...]
    conflict_drop_refs: tuple[str, ...]
    blocked: tuple[str, ...]


def build_publish_plan(destinations: list[PublishDestination], *, conflicted: bool) -> PublishPlan:
    """Route each destination to clean, conflict, or blocked (design.md §14.2).

    Args:
        destinations: The candidate destinations for this publish operation.
        conflicted: Whether the integration result being published is
            conflicted.

    Returns:
        A `PublishPlan` routing every destination.

    Postconditions:
        Every destination in `destinations` appears in exactly one of
        `PublishPlan.clean_drop_refs`, `PublishPlan.conflict_drop_refs`, or
        `PublishPlan.blocked` — the three outputs partition the input, they
        don't just filter it.

    Example:
        >>> capable = PublishDestination(
        ...     remote="laptop", node_id="laptop", node_kind="jj", conflict_capable=True
        ... )
        >>> not_capable = PublishDestination(remote="nas", node_id="nas", node_kind="git")
        >>> plan = build_publish_plan([capable, not_capable], conflicted=True)
        >>> plan.conflict_drop_refs
        ('laptop',)
        >>> plan.blocked
        ('nas',)
    """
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
    plan = PublishPlan(
        clean_drop_refs=tuple(clean_drop_refs),
        conflict_drop_refs=tuple(conflict_drop_refs),
        blocked=tuple(blocked),
    )
    assigned = [*plan.clean_drop_refs, *plan.conflict_drop_refs, *plan.blocked]
    assert sorted(assigned) == sorted(dest.remote for dest in destinations), (
        "build_publish_plan postcondition violated: not a partition of destinations"
    )
    return plan
