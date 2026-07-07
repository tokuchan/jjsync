import pytest


@pytest.mark.integration
@pytest.mark.xfail(
    reason="scan: remote-tracking ref discovery + classify_relationship not wired into "
    "the scan command/report yet (design.md §17.1's 'Remote targets' section)",
    strict=False,
)
def test_scan_command_shows_remote_target_status():
    """jjsync scan lists each configured remote's target tip with same/ahead/behind/diverged."""
    raise NotImplementedError
