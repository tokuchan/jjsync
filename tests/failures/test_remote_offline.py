from pathlib import Path

import pytest

from jjsync.backend.git_backend import FetchFailed, fetch
from support.repo_builders import add_remote


@pytest.mark.integration
def test_fetch_reports_offline_remote_without_crashing(git_repo: Path, tmp_path: Path):
    dead_remote = tmp_path / "does-not-exist"
    add_remote(git_repo, "origin", dead_remote)

    with pytest.raises(FetchFailed, match="origin"):
        fetch(git_repo, "origin")
