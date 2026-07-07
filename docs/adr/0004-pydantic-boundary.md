# pydantic at external-input boundaries, plain dataclasses internally

jjsync uses `pydantic.BaseModel` for data parsed from untrusted external
input — currently `config.py`'s `NodeInfo`, parsed from `.jjsync.toml` — and
plain frozen `dataclasses` for internal domain models that are always
constructed by trusted internal code (`RefTip`, `PublishDestination`,
`PublishPlan`, and future `SyncGraph`/`IntegrationResult`).

This boundary was not arbitrary: auditing `config.py` while making this
decision found that `parse_node_registry` silently accepted
`conflict_capable = "yes"` (a string) into a field declared `bool`, with no
error, because plain dataclasses don't validate at construction time. More
seriously, `conflict_capable = "false"` — a quoted string, an easy mistake
since TOML's real boolean is unquoted — evaluated as truthy, meaning jjsync
would treat a node as conflict-capable when an operator explicitly tried to
mark it not-capable, directly undermining the safety guarantee in
design.md §14.2 (conflicted jj commits must never reach a non-capable node).
Migrating `NodeInfo` to a pydantic model with strict field types closes this
class of bug at the parse boundary, where it belongs.

Internal models (`RefTip` and friends) stay plain dataclasses: their values
are always produced by already-typed, pyright-checked internal code, so
pydantic's runtime coercion/validation cost buys nothing there and would
just add overhead to objects that get constructed frequently (once per ref
during a scan, for example).

This is hard to reverse once external-parsing code depends on pydantic
models, it's a real trade-off (added dependency and per-construction
validation cost vs. safety at the boundary that actually needs it), and a
reader would reasonably wonder why only some models use pydantic — hence
recording the boundary rule here rather than leaving it to be rediscovered
or applied inconsistently later.
