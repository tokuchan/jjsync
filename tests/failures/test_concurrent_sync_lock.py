import pytest


@pytest.mark.integration
@pytest.mark.xfail(reason="failure: concurrent local sync lock not implemented yet (design.md §15.6, §19.3)", strict=False)
def test_second_concurrent_sync_is_rejected_by_lock():
    """A second sync process on the same repo fails fast instead of racing the first."""
    raise NotImplementedError
