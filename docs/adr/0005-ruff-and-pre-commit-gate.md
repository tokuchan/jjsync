# Use ruff (not flake8+isort+black) and a local pre-commit gate

The user asked for flake8, isort, and black, plus a commit gate that
everything must pass. We used `ruff` instead of the three named tools,
after confirming the substitution with the user first — this project
already set the precedent of picking the more complete/modern single tool
over the traditional default once (pyright over mypy, ADR 0003).

`ruff check` reimplements flake8's core (pyflakes) plus isort's import
sorting plus a curated set of common flake8 plugins (bugbear, pyupgrade,
etc.) in one pass; `ruff format` is a drop-in black-compatible formatter.
That's one dependency and one `pyproject.toml` config block instead of
three tools with three separate configs (flake8 doesn't even read
`pyproject.toml` natively without a plugin), and ruff is roughly one to two
orders of magnitude faster — which matters directly for a gate that runs
on every commit.

The gate itself uses the `pre-commit` framework (pre-commit.com) with
**local** hooks (`language: system`) that shell out to `uv run <tool>`,
rather than the upstream `ruff-pre-commit`/`black`/etc. hook repos. Local
hooks reuse this project's exact pinned tool versions from `uv.lock`;
pre-commit's normal mode would install and manage its own separate
virtualenv per hook, duplicating what `uv` already manages. The gate runs
`ruff check --fix`, `ruff format`, `pyright`, and the full `pytest` suite
(not just the fast `unit` marker subset) — the full suite runs in about
six seconds, and this project's own `/tdd` workflow already runs it before
every commit by convention, so gating on it isn't a new burden, just an
enforced version of existing practice.

This is hard to reverse once the config and every contributor's git hook
depend on it, it's a real trade-off (three separately-named, well-known
tools vs. one newer one; framework-managed vs. hand-rolled hook), and a
reader expecting the literally-requested tools would wonder why they
aren't here — hence recording it.
