import pytest

from jjsync.publish import PublishDestination, build_publish_plan


@pytest.mark.unit
def test_publish_plan_blocks_conflicted_result_from_git_nodes():
    git_dest = PublishDestination(remote="nas", node_id="nas", node_kind="git")

    plan = build_publish_plan([git_dest], conflicted=True)

    assert git_dest.remote not in plan.clean_drop_refs
    assert git_dest.remote not in plan.conflict_drop_refs
    assert git_dest.remote in plan.blocked
