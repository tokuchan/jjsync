import pytest


@pytest.mark.unit
@pytest.mark.xfail(reason="failure: corrupted .jjsync.toml handling not implemented yet (design.md §19.3)", strict=False)
def test_corrupted_config_reports_a_clear_error_not_a_traceback():
    """Malformed TOML in .jjsync.toml surfaces a config error, not an unhandled parser exception."""
    raise NotImplementedError
