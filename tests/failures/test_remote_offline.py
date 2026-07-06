import pytest


@pytest.mark.integration
@pytest.mark.xfail(reason="failure: offline remote handling not implemented yet (design.md §19.3)", strict=False)
def test_fetch_reports_offline_remote_without_crashing():
    """A remote pointed at a deleted/nonexistent local path fails fetch cleanly, not a stack trace."""
    raise NotImplementedError
