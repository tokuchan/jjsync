"""Shared fixtures: a fresh git or jj repo per test."""

from pathlib import Path

import pytest

from support.repo_builders import init_git_repo, init_jj_repo


@pytest.fixture
def git_repo(tmp_path: Path) -> Path:
    """A fresh plain-git repo (see `support.repo_builders.init_git_repo`)."""
    return init_git_repo(tmp_path / "repo")


@pytest.fixture
def jj_repo(tmp_path: Path) -> Path:
    """A fresh colocated jj repo (see `support.repo_builders.init_jj_repo`)."""
    return init_jj_repo(tmp_path / "repo")
