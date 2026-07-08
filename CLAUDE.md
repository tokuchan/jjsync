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

## Code quality conventions

- **Type signatures**: every function, full strict signatures. Check with
  `uv run pyright` (strict mode, covers both `src/` and `tests/` — see
  `docs/adr/0003`). Zero errors is the bar; fix findings, don't suppress them.
  `pyright` is installed as `pyright[nodejs]` (bundled Node binary via a normal
  wheel), not plain `pyright` — plain `pyright` depends on `nodeenv` fetching
  Node live, which can hit SSL/network failures in sandboxed environments.
- **Docstrings**: Google style (Args/Returns/Raises/Example) on every function.
  Add `Invariants:`/`Preconditions:`/`Postconditions:` sections wherever a
  function genuinely has one — not boilerplate on every function, but mandatory
  when true. A docstring should answer "what can I rely on before calling this,
  and what can I rely on after," not just restate the signature.
- **Doctests**: only on pure, deterministic functions (no subprocess/
  filesystem/network side effects) — faking that setup inline for a function
  that needs it would be noise, not documentation. Wired in via
  `--doctest-modules` in `addopts`; bare `uv run pytest` runs them automatically
  alongside the rest of the suite.
- **Runtime contract checks**: `raise ValueError` (or another real exception)
  for preconditions — a caller can violate them, so they must never silently
  vanish under `python -O`. Plain `assert` for postconditions — internal
  self-checks ("did this implementation uphold its own contract"), and jjsync
  has no reason to ever run under `-O`.
- **Property tests** (`hypothesis`): only for pure functions with a real,
  statable invariant (round-trip, idempotence, partition/exhaustiveness) —
  augmenting example tests, never replacing them, and never mocking
  subprocess-backed behavior (same rule as `docs/adr/0002`, extended to
  property tests). If you add a new pure function with a real invariant,
  consider whether it deserves one — but don't fuzz for its own sake.
- **pydantic vs plain dataclass** (see `docs/adr/0004`): pydantic `BaseModel`
  for anything parsed from untrusted external input (config files, and any
  future CLI-argument-derived model beyond what Click itself validates) —
  plain frozen `dataclass` for internal domain models always constructed by
  trusted, already-type-checked internal code. Don't reach for pydantic by
  default; reach for it at the boundary where external data enters.
- **Contract-coverage audits**: after adding or changing a documented
  Invariant/Precondition/Postcondition, check whether a test actually
  exercises it — not just that the function is called somewhere, but that
  violating the contract would fail a test. A documented contract with no
  test behind it is a gap, found this way twice already in this project's
  history (see the "contract-coverage audit" commit for what that looked
  like in practice).
- **Coverage**: `uv run pytest --cov=jjsync --cov-report=term-missing` for
  visibility. No enforced `--cov-fail-under` gate — the xfail-stub-backlog
  development style means coverage rises naturally as stubs get implemented,
  and a threshold picked before that settles would be arbitrary.
- **Lint/format**: `ruff` (not flake8+isort+black — see `docs/adr/0005`).
  `uv run ruff check --fix .` then `uv run ruff format .` before committing if
  you didn't let the commit gate do it for you. Rules: E/W (pycodestyle), F
  (pyflakes), I (isort), B (bugbear), UP (pyupgrade). Line length 110.

## Commit gate

`.pre-commit-config.yaml` defines a local (`language: system`, `uv run`-based)
pre-commit gate: `ruff check --fix`, `ruff format`, `pyright`, then the full
`pytest` suite — see `docs/adr/0005`. Each clone needs to run
`uv run pre-commit install` once (`.git/hooks/pre-commit` isn't committed,
same as any git hook). If the gate blocks a commit, fix the actual finding —
don't reach for `git commit --no-verify` to route around it; that defeats the
reason this gate exists. To run it manually without committing:
`uv run pre-commit run --all-files`.

In a sandboxed agent environment: the hook's `uv run` subprocess doesn't
inherit ad-hoc `UV_CACHE_DIR` exports set only for a single sandboxed Bash
call, and `~/.cache/uv` (uv's real default) is typically read-only under
sandboxing — so `git commit` on any commit that touches `.py` files may need
to run with the sandbox disabled for that one command. This is a sandbox/
environment quirk, not a reason to skip the gate or pass `--no-verify`.
