import pytest

from support.repo_builders import init_git_repo, init_jj_repo


@pytest.fixture
def git_repo(tmp_path):
    return init_git_repo(tmp_path / "repo")


@pytest.fixture
def jj_repo(tmp_path):
    return init_jj_repo(tmp_path / "repo")
