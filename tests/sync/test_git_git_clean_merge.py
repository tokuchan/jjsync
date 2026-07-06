import pytest


@pytest.mark.integration
@pytest.mark.xfail(reason="sync: git-git clean merge not implemented yet (design.md §19.2, §13)", strict=False)
def test_git_git_clean_merge():
    """Two Git nodes with non-conflicting drop branches merge cleanly via GitBackend."""
    raise NotImplementedError
