from pathlib import Path

import pytest

from jjsync.backend.git_backend import GitMergeConflict, integrate
from support.repo_builders import checkout, checkout_new_branch, commit_file, make_drop_branch


@pytest.mark.integration
def test_octopus_merge_of_three_or_more_candidates_still_reports_git_merge_conflict(git_repo: Path):
    # design.md §13.1 step 5-7: local drop refs, remote direct refs, and
    # remote drop refs are all merged together -- so `integrate` can be
    # asked to merge 2+ candidate_refs at once alongside `target`, which
    # makes `git merge` use the octopus strategy (>2 total parents), not a
    # plain two-way merge. Octopus reports conflicts differently ("Simple
    # merge did not work, trying automatic merge" / non-zero with no
    # `MERGE_HEAD`) -- confirm `integrate` still raises `GitMergeConflict`
    # rather than surfacing that as an unhandled failure.
    checkout_new_branch(git_repo, "temp1")
    commit_file(git_repo, "shared.txt", "from sender one\n", "commit on temp1")
    make_drop_branch(git_repo, sender_id="laptop", encoded_target="main", ref="temp1")

    checkout(git_repo, "main")
    checkout_new_branch(git_repo, "temp2")
    commit_file(git_repo, "shared.txt", "from sender two\n", "commit on temp2")
    make_drop_branch(git_repo, sender_id="nas", encoded_target="main", ref="temp2")

    checkout(git_repo, "main")
    commit_file(git_repo, "shared.txt", "from local, conflicting\n", "commit on main")

    with pytest.raises(GitMergeConflict):
        integrate(
            git_repo,
            target="main",
            candidate_refs=["refs/heads/synced/laptop/main", "refs/heads/synced/nas/main"],
        )
