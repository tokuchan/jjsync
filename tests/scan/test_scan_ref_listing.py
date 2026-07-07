from pathlib import Path

import pytest

from jjsync.backend.git_backend import list_ref_tips
from support.repo_builders import make_drop_branch


@pytest.mark.integration
def test_lists_local_target_and_sender_drop_branch_tips(git_repo: Path):
    make_drop_branch(git_repo, sender_id="laptop", encoded_target="main")

    tips = list_ref_tips(git_repo, target="main")
    by_source = {tip.source: tip for tip in tips}

    assert by_source["local"].target == "main"
    assert by_source["drop"].sender_id == "laptop"
    assert by_source["drop"].target == "main"
    assert by_source["drop"].commit_id == by_source["local"].commit_id
