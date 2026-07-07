from pathlib import Path

import pytest

from jjsync.lock import SyncLockHeld, sync_lock


@pytest.mark.integration
def test_second_concurrent_sync_is_rejected_by_lock(git_repo: Path):
    with sync_lock(git_repo, backend="git"):
        with pytest.raises(SyncLockHeld):
            with sync_lock(git_repo, backend="git"):
                pass
