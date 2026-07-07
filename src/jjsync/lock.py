"""A local sync lock preventing concurrent syncs against one repo (design.md §15.6)."""

import os
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Literal


class SyncLockHeld(Exception):
    """Raised when a sync is already running against the same repo."""


@contextmanager
def sync_lock(repo_path: Path, *, backend: Literal["jj", "git"]) -> Generator[None]:
    """Hold an exclusive lock for the duration of a sync operation.

    Uses an exclusively-created lock file — ``.git/jjsync.lock`` for a Git
    repo, ``.jj/jjsync.lock`` for a jj repo (design.md §15.6) — released on
    exit from the `with` block, including on exception.

    Args:
        repo_path: The repository's working directory.
        backend: Which backend's metadata directory (``.git`` or ``.jj``)
            the lock file lives under.

    Yields:
        Nothing; the `with` block runs while the lock is held.

    Raises:
        SyncLockHeld: If another sync is already running against the same
            repo (the lock file already exists).
    """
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
