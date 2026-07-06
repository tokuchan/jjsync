from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class RefTip:
    name: str
    commit_id: str
    source: Literal["local", "drop"]
    sender_id: str | None
    target: str
