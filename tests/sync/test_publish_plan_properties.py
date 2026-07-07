import string

import pytest
from hypothesis import given
from hypothesis import strategies as st

from jjsync.publish import PublishDestination, build_publish_plan

_destinations = st.lists(
    st.builds(
        PublishDestination,
        remote=st.text(alphabet=string.ascii_lowercase, min_size=1, max_size=5),
        node_id=st.one_of(st.none(), st.text(alphabet=string.ascii_lowercase, min_size=1, max_size=5)),
        node_kind=st.sampled_from(["jj", "git", "unknown"]),
        conflict_capable=st.booleans(),
    ),
    unique_by=lambda dest: dest.remote,
)


@pytest.mark.unit
@given(destinations=_destinations, conflicted=st.booleans())
def test_build_publish_plan_partitions_every_destination(
    destinations: list[PublishDestination], conflicted: bool
) -> None:
    plan = build_publish_plan(destinations, conflicted=conflicted)

    all_remotes = {dest.remote for dest in destinations}
    assigned = list(plan.clean_drop_refs) + list(plan.conflict_drop_refs) + list(plan.blocked)

    # Every destination appears exactly once across the three buckets: a
    # partition, not merely a filter (no destination dropped, none doubled).
    assert set(assigned) == all_remotes
    assert len(assigned) == len(all_remotes)
