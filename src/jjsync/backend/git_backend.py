import re
import subprocess
from pathlib import Path

from jjsync.model import RefTip
from jjsync.refs import decode_target, encode_target

_DROP_BRANCH_RE = re.compile(r"^refs/heads/synced/(?P<sender_id>[^/]+)/(?P<encoded_target>.+)$")


def list_ref_tips(repo_path: Path, target: str) -> list[RefTip]:
    result = subprocess.run(
        ["git", "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads/"],
        cwd=repo_path,
        capture_output=True,
        text=True,
        check=True,
    )
    encoded_target = encode_target(target)
    tips = []
    for line in result.stdout.splitlines():
        refname, commit_id = line.split(" ", 1)
        if refname == f"refs/heads/{target}":
            tips.append(
                RefTip(name=refname, commit_id=commit_id, source="local", sender_id=None, target=target)
            )
            continue
        match = _DROP_BRANCH_RE.match(refname)
        if match and match.group("encoded_target") == encoded_target:
            tips.append(
                RefTip(
                    name=refname,
                    commit_id=commit_id,
                    source="drop",
                    sender_id=match.group("sender_id"),
                    target=decode_target(match.group("encoded_target")),
                )
            )
    return tips
