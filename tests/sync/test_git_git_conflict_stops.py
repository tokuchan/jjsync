import pytest


@pytest.mark.integration
@pytest.mark.xfail(
    reason="sync: GitBackend must stop on merge conflict, not complete it (design.md §19.2, §13.2)",
    strict=False,
)
def test_git_git_merge_conflict_stops_and_reports_failed_ref():
    """GitBackend halts on a real merge conflict and leaves the repo in Git's conflict state."""
    raise NotImplementedError
