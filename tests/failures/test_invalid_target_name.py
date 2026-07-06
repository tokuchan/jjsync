import pytest


@pytest.mark.unit
@pytest.mark.xfail(reason="failure: target name validation not implemented yet (design.md §5.2, §19.3)", strict=False)
def test_empty_target_name_is_rejected():
    """An empty or otherwise unencodable target name is rejected before touching any ref."""
    raise NotImplementedError
