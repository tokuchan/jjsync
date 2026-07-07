from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class RefTip:
    name: str
    commit_id: str
    source: Literal["local", "drop", "remote-target"]
    sender_id: str | None
    target: str
    remote: str | None = None
    relationship: Literal["same", "ahead", "behind", "diverged"] | None = None
