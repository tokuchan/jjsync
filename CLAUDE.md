# jjsync — agent instructions

## Implementation process (required)

Implementation of jjsync happens **exclusively via the `/tdd` skill**, invoked
repeatedly — one tracer-bullet cycle (RED → GREEN → commit) per invocation, never
as a single bulk session. `/tdd` may be run in autonomous/background mode across
many invocations, but each invocation must still complete only one small vertical
slice before committing. Never write implementation to satisfy imagined shape
ahead of a real test.

Follow design.md's milestone ordering (§20) as the vertical-slice sequence:
milestone 1 (read-only `scan`) before milestone 2 (Git backend sync), before
milestone 3 (jj backend clean sync), etc. Don't jump ahead to a later milestone's
behavior before the current one is solid.

Before writing a test for a behavior:

- Consult `CONTEXT.md` for this project's vocabulary — test names and interface
  names should use its terms (Node, Target, Drop branch, Conflict-capable node,
  Conflict policy, Integration, Publish plan), not synonyms.
- Consult `docs/adr/` for constraints already decided in the area you're touching.

`tests/` contains `xfail`/`skip`-marked stub tests for scenarios drawn from
design.md §19 (the backend/scenario matrix, config parsing, failure cases). These
are a **checklist, not a spec** — when you pick one up, replace it with a real RED
test for the one behavior it names; do not bulk-implement code to satisfy several
stub shapes at once.

Use `/commit` to create each commit, with the behavior name as the hint. If
`/commit` doesn't resolve in your environment, create the commit directly via
`git commit` with the same behavior-name convention — don't skip committing.
If GPG commit signing fails non-interactively (pinentry timeout, no agent),
that's an environment problem, not license to silently pass `--no-gpg-sign`:
ask the user how they want to proceed, same as any other signing bypass.

Do not push to any remote until the full plan (see the plan file referenced in
this project's `/grill-with-docs` session) is complete.

## Test suite conventions

- Real `jj`/`git` subprocesses in temp repos for integration tests — never mock
  the backend interface (see `docs/adr/0002`).
- `approvaltests` for approval tests (Rich console reports, JSON schemas only —
  see `docs/adr/0001`); scrub hash-like tokens and tmp-dir paths, and render Rich
  output through a fixed-width, `no_color=True` `Console`.
- Tests live under `tests/<subject>/`, not split by unit/integration/approval —
  use the `unit`, `integration`, `approval` pytest markers instead
  (`pytest -m unit` for the fast inner loop).
- jj-backend tests are skipped (not failed) when `jj` isn't on `PATH`.
