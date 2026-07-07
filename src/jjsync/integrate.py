"""Candidate-tip reduction for integration (design.md §12.3)."""

from collections.abc import Callable


def reduce_to_heads(candidates: list[str], *, is_ancestor: Callable[[str, str], bool]) -> list[str]:
    """Reduce candidate revisions to a minimal antichain of heads.

    Drops any candidate that's an ancestor of another candidate, so the
    remaining set is exactly the revisions worth merging — nothing already
    reachable from something else in the set.

    Args:
        candidates: The candidate revisions (commit ids, or any string
            `is_ancestor` can compare).
        is_ancestor: A predicate ``is_ancestor(a, b)`` returning whether `a`
            is an ancestor of `b`. Backend-agnostic by design — callers pass
            a real ancestry check (e.g. `jjsync.backend.git_backend.is_ancestor`
            bound to a repo) or a fake one in tests.

    Returns:
        The subset of `candidates` that are heads (in `candidates` order).

    Postconditions:
        The result is a subset of `candidates`, and no element of the
        result is an ancestor of another element of the result (it's an
        antichain under `is_ancestor`).

    Example:
        >>> ancestry = {("a", "b")}  # a is an ancestor of b
        >>> reduce_to_heads(["a", "b", "c"], is_ancestor=lambda x, y: (x, y) in ancestry)
        ['b', 'c']
    """
    result = [
        candidate
        for candidate in candidates
        if not any(is_ancestor(candidate, other) for other in candidates if other != candidate)
    ]
    assert all(not is_ancestor(x, y) for x in result for y in result if x != y), (
        "reduce_to_heads postcondition violated: result is not an antichain"
    )
    return result
