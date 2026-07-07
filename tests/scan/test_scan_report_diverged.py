from pathlib import Path

import pytest

from jjsync.backend.git_backend import classify_relationship
from support.repo_builders import checkout, checkout_new_branch, commit_file


@pytest.mark.integration
def test_flags_diverged_when_neither_tip_is_an_ancestor_of_the_other(git_repo: Path):
    checkout_new_branch(git_repo, "other")
    other_commit = commit_file(git_repo, "other.txt", "from other\n", "commit on other")
    checkout(git_repo, "main")
    main_commit = commit_file(git_repo, "main.txt", "from main\n", "commit on main")

    assert classify_relationship(git_repo, main_commit, other_commit) == "diverged"


@pytest.mark.integration
def test_flags_ahead_when_local_tip_descends_from_the_other(git_repo: Path):
    base_commit = commit_file(git_repo, "base.txt", "base\n", "base commit")
    ahead_commit = commit_file(git_repo, "ahead.txt", "ahead\n", "ahead commit")

    assert classify_relationship(git_repo, ahead_commit, base_commit) == "ahead"
