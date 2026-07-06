# Integration tests drive real `jj`/`git` subprocesses, not mocked backends

The `JjBackend`/`GitBackend` split (design.md §6) exists specifically because each
backend shells out to real tools and has to cope with their real behavior — jj's
conflict representation, Git's non-fast-forward push rejection, non-bare checkout
restrictions, and so on. We decided integration tests build real throwaway temp
repos (via `tmp_path`) wired together as local `file://` remotes — no network —
and run the actual backend code against real `jj`/`git` binaries, rather than
mocking or faking the backend interface.

Mocking the backend would only re-assert what we already believe jj/git do; it
would not catch a real behavior mismatch, which is the primary risk this tool
carries (design.md §4.3: pure Git cannot safely consume all jj conflict states).

This is hard to reverse once hundreds of tests depend on real temp-repo fixtures
instead of fakes, and mocking would have been the faster, more conventional
default — hence recording the trade-off (fidelity vs. speed) here. `jj`-backend
tests are skipped, not failed, when `jj` isn't on `PATH`, so the tradeoff doesn't
block contributors without it installed.
