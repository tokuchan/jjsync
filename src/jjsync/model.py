"""Internal domain models for ref discovery (design.md §10).

`RefTip` is always constructed by trusted internal code from parsed git/jj
output — see ADR 0004 for why it stays a plain dataclass rather than a
pydantic model.
"""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class RefTip:
    """One ref's tip, classified by where it came from.

    Attributes:
        name: The full ref name, e.g. ``"refs/heads/main"`` or
            ``"refs/remotes/origin/synced/laptop/main"``.
        commit_id: The commit the ref currently points at.
        source: Where this tip came from: ``"local"`` (the target's own
            branch/bookmark), ``"drop"`` (a sender-scoped drop branch,
            local or fetched from a remote), or ``"remote-target"`` (a
            remote's direct target branch).
        sender_id: The sending node's id, for ``source == "drop"`` tips;
            `None` otherwise.
        target: The sync target name this tip belongs to (decoded, not the
            percent-encoded ref-segment form).
        remote: The remote this tip was discovered on, for
            ``source == "remote-target"`` tips; `None` for local tips.
        relationship: How this tip relates to the local target tip — one of
            ``"same"``, ``"ahead"``, ``"behind"``, ``"diverged"`` — set by
            `jjsync.backend.git_backend.scan_tips` for remote-target tips;
            `None` until classified.
    """

    name: str
    commit_id: str
    source: Literal["local", "drop", "remote-target"]
    sender_id: str | None
    target: str
    remote: str | None = None
    relationship: Literal["same", "ahead", "behind", "diverged"] | None = None
