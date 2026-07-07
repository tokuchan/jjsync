# Use pyright for static type checking, not mypy

jjsync adopted full type signatures across the codebase and needed a static
type checker to enforce them. We chose `pyright` (strict mode) over `mypy`.

`pyright` generally has more complete and accurate type inference than
`mypy` — particularly for generics, `TypedDict`, `Protocol`, and narrowing
edge cases — and is noticeably faster, which matters once it runs on every
change in a pre-commit hook or CI. `pyright` also natively understands
PEP 681 (`@dataclass_transform`), which `pydantic` v2 implements, so it
works cleanly with pydantic models without needing a plugin the way `mypy`
does.

`mypy`'s main advantage — its broad plugin ecosystem — wasn't decisive here:
pydantic v2's native PEP 681 support means jjsync doesn't need mypy's
pydantic plugin to get accurate checking of pydantic models.

This is hard to reverse once CI/tooling config depends on it, and a reader
familiar with mypy's ubiquity as the "default" Python type checker would
reasonably wonder why it wasn't the pick — hence recording the trade-off
here.
