from pathlib import Path

import pytest

from jjsync.backend import detect_backend
from support.markers import requires_jj


@pytest.mark.integration
def test_detects_git_backend_for_a_plain_git_repo(git_repo: Path):
    assert detect_backend(git_repo) == "git"


@pytest.mark.integration
@requires_jj
def test_detects_jj_backend_for_a_jj_repo(jj_repo: Path):
    assert detect_backend(jj_repo) == "jj"
