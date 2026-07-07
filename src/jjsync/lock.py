import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Literal


class SyncLockHeld(Exception):
    pass


@contextmanager
def sync_lock(repo_path: Path, *, backend: Literal["jj", "git"]) -> Iterator[None]:
    lock_dir = ".jj" if backend == "jj" else ".git"
    lock_path = repo_path / lock_dir / "jjsync.lock"
    try:
        fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise SyncLockHeld(f"sync already running (lock held: {lock_path})") from None
    try:
        yield
    finally:
        os.close(fd)
        lock_path.unlink()
