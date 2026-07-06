import pytest


@pytest.mark.integration
@pytest.mark.xfail(reason="scan: divergence detection not implemented yet (design.md §17.1)", strict=False)
def test_scan_report_flags_diverged_remote_target():
    """A remote target tip that isn't an ancestor/descendant of local shows 'diverged'."""
    raise NotImplementedError
