import pytest


@pytest.mark.unit
@pytest.mark.xfail(reason="publish: publish-plan generation not implemented yet (design.md §18.4)", strict=False)
def test_publish_plan_blocks_conflicted_result_from_git_nodes():
    """A conflicted integration result never appears in a Git node's clean_drop_refs."""
    raise NotImplementedError
