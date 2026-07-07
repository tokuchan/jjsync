from typing import Callable


def reduce_to_heads(candidates: list[str], *, is_ancestor: Callable[[str, str], bool]) -> list[str]:
    return [
        candidate
        for candidate in candidates
        if not any(is_ancestor(candidate, other) for other in candidates if other != candidate)
    ]
