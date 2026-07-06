import pytest
from approvaltests import Options, verify
from approvaltests.scrubbers.scrubbers import create_regex_scrubber

from jjsync.backend.git_backend import list_ref_tips
from jjsync.report import render_scan_report
from support.console import make_capturing_console
from support.markers import requires_jj
from support.repo_builders import make_drop_branch

_SCRUB_HASHES = Options().with_scrubber(
    create_regex_scrubber(r"[0-9a-f]{7,40}", lambda i: f"<sha:{i}>")
)


@pytest.mark.approval
@pytest.mark.integration
@requires_jj
def test_scan_report_lists_local_and_drop_branch_tips(jj_repo):
    # A colocated jj repo exports its bookmarks as real Git refs, so the same
    # ref-tip listing used for a plain Git repo applies unchanged here.
    make_drop_branch(jj_repo, sender_id="laptop", encoded_target="main")
    tips = list_ref_tips(jj_repo, target="main")

    console, buffer = make_capturing_console()
    render_scan_report(console, target="main", node_id="asgard", backend="jj", tips=tips)

    verify(buffer.getvalue(), options=_SCRUB_HASHES)
