from pathlib import Path

import pytest

from jjsync.backend.git_backend import GitMergeConflict, integrate
from support.repo_builders import checkout, checkout_new_branch, commit_file, make_drop_branch


@pytest.mark.integration
def test_git_git_merge_conflict_stops_and_reports_failed_ref(git_repo: Path):
    checkout_new_branch(git_repo, "temp")
    commit_file(git_repo, "shared.txt", "from drop sender\n", "commit on temp")
    make_drop_branch(git_repo, sender_id="laptop", encoded_target="main", ref="temp")
    checkout(git_repo, "main")
    commit_file(git_repo, "shared.txt", "from local, conflicting\n", "commit on main")

    with pytest.raises(GitMergeConflict, match="refs/heads/synced/laptop/main"):
        integrate(git_repo, target="main", candidate_refs=["refs/heads/synced/laptop/main"])

    # design.md §13.2: GitBackend must leave the repo in Git's own conflict
    # state (not abort the merge) so the user can resolve it with plain git.
    assert (git_repo / ".git" / "MERGE_HEAD").exists()
